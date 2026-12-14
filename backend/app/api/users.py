import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.auth import AdminUser
from app.db import get_db
from app.models import Profile
from app.schemas.users import AdminUserOut, AdminUserUpdate, UserInvite
from app.services.supabase_admin import SupabaseAdmin, SupabaseAdminError, get_supabase_admin

router = APIRouter(prefix="/users", tags=["users"])

Db = Annotated[Session, Depends(get_db)]
Auth = Annotated[SupabaseAdmin, Depends(get_supabase_admin)]


@router.get("", response_model=list[AdminUserOut])
def list_users(_admin: AdminUser, db: Db, include_inactive: bool = True):
    stmt = select(Profile)
    if not include_inactive:
        stmt = stmt.where(Profile.is_active.is_(True))
    return db.scalars(stmt.order_by(Profile.first_name, Profile.last_name)).all()


@router.post("", response_model=AdminUserOut, status_code=status.HTTP_201_CREATED)
def invite_user(body: UserInvite, _admin: AdminUser, db: Db, auth: Auth):
    email = body.email.lower()
    if db.scalar(select(Profile.id).where(Profile.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    try:
        user_id = auth.invite(email)
    except SupabaseAdminError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Could not send invitation") from exc

    profile = Profile(
        id=user_id,
        email=email,
        first_name=body.first_name,
        last_name=body.last_name,
        member_type=body.member_type,
        role=body.role,
        joined_at=body.joined_at,
    )
    db.add(profile)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        # Don't leave an auth user without a profile behind.
        try:
            auth.delete_user(user_id)
        except SupabaseAdminError:
            pass
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered") from exc
    return profile


@router.patch("/{user_id}", response_model=AdminUserOut)
def update_user(user_id: uuid.UUID, body: AdminUserUpdate, admin: AdminUser, db: Db, auth: Auth):
    profile = db.get(Profile, user_id)
    if profile is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    changes = body.model_dump(exclude_unset=True)
    if profile.id == admin.id and (
        changes.get("is_active") is False or changes.get("role") == "normal"
    ):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot lock yourself out")

    if "is_active" in changes and changes["is_active"] is not None:
        try:
            auth.set_banned(profile.id, banned=not changes["is_active"])
        except SupabaseAdminError as exc:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Could not update account") from exc

    for field, value in changes.items():
        if value is None and field != "position":
            continue
        setattr(profile, field, value)
    db.commit()
    return profile
