from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.db import get_db
from app.models import Profile
from app.schemas.users import MemberOut, MemberType

router = APIRouter(prefix="/members", tags=["members"])


@router.get("", response_model=list[MemberOut])
def list_members(
    _user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    q: Annotated[str | None, Query(max_length=100)] = None,
    member_type: MemberType | None = None,
):
    """Active members only. Inactive members are visible to admins via /users."""
    stmt = select(Profile).where(Profile.is_active.is_(True))
    if member_type:
        stmt = stmt.where(Profile.member_type == member_type)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Profile.first_name.ilike(like), Profile.last_name.ilike(like)))
    return db.scalars(stmt.order_by(Profile.first_name, Profile.last_name)).all()
