import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import AdminUser, CurrentUser
from app.db import get_db
from app.models import Group, GroupMember, Profile
from app.schemas.groups import (
    DirectorUpdate,
    GroupCreate,
    GroupDetail,
    GroupMemberOut,
    GroupSummary,
    GroupUpdate,
)
from app.services.groups import MAX_DIRECTORS, active_directors, unique_slug

router = APIRouter(prefix="/groups", tags=["groups"])
Db = Annotated[Session, Depends(get_db)]


def _get_group(db: Session, group_id: uuid.UUID, *, lock: bool = False) -> Group:
    stmt = select(Group).where(Group.id == group_id)
    if lock:
        # Serialises concurrent changes to one group so the director limit can't be overshot
        stmt = stmt.with_for_update()
    group = db.scalar(stmt)
    if group is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Group not found")
    return group


def _member_rows(db: Session, group: Group) -> list[tuple[GroupMember, Profile]]:
    """Active members only: leaving the colla removes someone from every list."""
    return list(
        db.execute(
            select(GroupMember, Profile)
            .join(Profile, Profile.id == GroupMember.user_id)
            .where(GroupMember.group_id == group.id, Profile.is_active.is_(True))
            .order_by(Profile.first_name, Profile.last_name)
        ).all()
    )


def _summary(db: Session, group: Group) -> GroupSummary:
    rows = _member_rows(db, group)
    return GroupSummary(
        id=group.id,
        slug=group.slug,
        name=group.name,
        description=group.description,
        visibility=group.visibility,
        has_directors=group.has_directors,
        member_count=len(rows),
        director_count=sum(1 for member, _ in rows if member.is_director),
    )


def _detail(db: Session, group: Group) -> GroupDetail:
    summary = _summary(db, group)
    return GroupDetail(
        **summary.model_dump(),
        max_directors=MAX_DIRECTORS,
        members=[
            GroupMemberOut(
                id=profile.id,
                first_name=profile.first_name,
                last_name=profile.last_name,
                member_type=profile.member_type,
                is_director=member.is_director,
            )
            for member, profile in _member_rows(db, group)
        ],
    )


@router.get("", response_model=list[GroupSummary])
def list_groups(user: CurrentUser, db: Db):
    """The junta sees every group; everybody else only open groups and their own."""
    groups = list(db.scalars(select(Group).order_by(Group.name)))
    if user.role != "admin":
        mine = set(db.scalars(select(GroupMember.group_id).where(GroupMember.user_id == user.id)))
        groups = [g for g in groups if g.visibility == "open" or g.id in mine]
    return [_summary(db, g) for g in groups]


@router.post("", response_model=GroupDetail, status_code=status.HTTP_201_CREATED)
def create_group(body: GroupCreate, _admin: AdminUser, db: Db):
    name = body.name.strip()
    if db.scalar(select(Group.id).where(func.lower(Group.name) == name.lower())):
        raise HTTPException(status.HTTP_409_CONFLICT, "A group with that name already exists")
    group = Group(
        slug=unique_slug(db, name),
        name=name,
        description=body.description.strip(),
        visibility=body.visibility,
    )
    db.add(group)
    db.commit()
    return _detail(db, group)


@router.get("/{group_id}", response_model=GroupDetail)
def read_group(group_id: uuid.UUID, _admin: AdminUser, db: Db):
    return _detail(db, _get_group(db, group_id))


@router.patch("/{group_id}", response_model=GroupDetail)
def update_group(group_id: uuid.UUID, body: GroupUpdate, _admin: AdminUser, db: Db):
    group = _get_group(db, group_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(group, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    return _detail(db, group)


@router.put("/{group_id}/members/{user_id}", response_model=GroupDetail)
def add_member(group_id: uuid.UUID, user_id: uuid.UUID, _admin: AdminUser, db: Db):
    group = _get_group(db, group_id)
    target = db.get(Profile, user_id)
    if target is None or not target.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Active member not found")
    if db.get(GroupMember, (group.id, user_id)) is None:
        db.add(GroupMember(group_id=group.id, user_id=user_id))
        db.commit()
    return _detail(db, group)


@router.delete("/{group_id}/members/{user_id}", response_model=GroupDetail)
def remove_member(group_id: uuid.UUID, user_id: uuid.UUID, _admin: AdminUser, db: Db):
    group = _get_group(db, group_id)
    member = db.get(GroupMember, (group.id, user_id))
    if member is not None:
        db.delete(member)  # a director who leaves the group stops being one
        db.commit()
    return _detail(db, group)


@router.patch("/{group_id}/members/{user_id}", response_model=GroupDetail)
def set_director(
    group_id: uuid.UUID, user_id: uuid.UUID, body: DirectorUpdate, _admin: AdminUser, db: Db
):
    group = _get_group(db, group_id, lock=True)
    if not group.has_directors:
        raise HTTPException(status.HTTP_409_CONFLICT, "This group has no directors")
    member = db.get(GroupMember, (group.id, user_id))
    if member is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not a member of this group")
    if body.is_director and not member.is_director:
        if active_directors(db, group) >= MAX_DIRECTORS:
            raise HTTPException(
                status.HTTP_409_CONFLICT, f"A group can have at most {MAX_DIRECTORS} directors"
            )
    member.is_director = body.is_director
    db.commit()
    return _detail(db, group)
