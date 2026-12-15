import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.auth import CurrentUser
from app.core.permissions import MusicDirector
from app.db import get_db
from app.models import MusicMemberFlag, Profile
from app.schemas.music import AttendanceRow, DirectorMemberRow, GoodLevelUpdate
from app.services import music
from app.services.groups import is_director

router = APIRouter(prefix="/music", tags=["music"])
Db = Annotated[Session, Depends(get_db)]


def _active_members(db: Session) -> list[Profile]:
    return list(
        db.scalars(
            select(Profile)
            .where(Profile.is_active.is_(True))
            .order_by(Profile.first_name, Profile.last_name)
        )
    )


def require_admin_or_director(user: CurrentUser, db: Db) -> Profile:
    if user.role != "admin" and not is_director(db, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Junta or music directors only")
    return user


@router.get("/attendance", response_model=list[AttendanceRow])
def attendance(_user: Annotated[Profile, Depends(require_admin_or_director)], db: Db):
    """Counters for the junta and the directors. No "bon nivell", no priority."""
    counts = music.attendance_counts(db, clock.today().year)
    return [
        AttendanceRow(
            id=p.id,
            first_name=p.first_name,
            last_name=p.last_name,
            member_type=p.member_type,
            rehearsals_attended=counts.get(p.id, 0),
            minimum=music.MIN_REHEARSALS_PER_YEAR,
            below_minimum=counts.get(p.id, 0) < music.MIN_REHEARSALS_PER_YEAR,
        )
        for p in _active_members(db)
    ]


@router.get("/members", response_model=list[DirectorMemberRow])
def members(_director: MusicDirector, db: Db):
    """Directors only: attendance plus the private "bon nivell" mark and resulting priority."""
    counts = music.attendance_counts(db, clock.today().year)
    good = music.good_level_ids(db)
    return [
        DirectorMemberRow(
            id=p.id,
            first_name=p.first_name,
            last_name=p.last_name,
            member_type=p.member_type,
            rehearsals_attended=counts.get(p.id, 0),
            minimum=music.MIN_REHEARSALS_PER_YEAR,
            below_minimum=counts.get(p.id, 0) < music.MIN_REHEARSALS_PER_YEAR,
            good_level=p.id in good,
            has_priority=music.has_priority(p, counts, good),
        )
        for p in _active_members(db)
    ]


@router.patch("/members/{user_id}", response_model=DirectorMemberRow)
def set_good_level(user_id: uuid.UUID, body: GoodLevelUpdate, _director: MusicDirector, db: Db):
    person = db.get(Profile, user_id)
    if person is None or not person.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Active member not found")
    flag = db.get(MusicMemberFlag, user_id)
    if flag is None:
        flag = MusicMemberFlag(user_id=user_id)
        db.add(flag)
    flag.good_level = body.good_level
    db.commit()
    counts = music.attendance_counts(db, clock.today().year)
    good = music.good_level_ids(db)
    return DirectorMemberRow(
        id=person.id,
        first_name=person.first_name,
        last_name=person.last_name,
        member_type=person.member_type,
        rehearsals_attended=counts.get(person.id, 0),
        minimum=music.MIN_REHEARSALS_PER_YEAR,
        below_minimum=counts.get(person.id, 0) < music.MIN_REHEARSALS_PER_YEAR,
        good_level=person.id in good,
        has_priority=music.has_priority(person, counts, good),
    )
