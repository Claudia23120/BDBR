from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.auth import CurrentUser
from app.db import get_db
from app.models import Event, EventAttendee, Profile
from app.schemas.music import MyStats
from app.schemas.users import MeOut, MeUpdate
from app.services import music
from app.services.groups import is_director

router = APIRouter(prefix="/me", tags=["me"])

# Columns that cannot be null: an explicit null from the client is ignored.
_NOT_NULLABLE = {
    "first_name",
    "last_name",
    "show_birthday",
    "notify_bolos",
    "notify_meetings",
    "notify_rehearsals",
    "push_bolos",
    "push_meetings",
    "push_rehearsals",
}


def _me(db: Session, user: Profile) -> MeOut:
    out = MeOut.model_validate(user)
    out.is_music_director = is_director(db, user)
    return out


@router.get("", response_model=MeOut)
def read_me(user: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    return _me(db, user)


@router.patch("", response_model=MeOut)
def update_me(body: MeUpdate, user: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    for field, value in body.model_dump(exclude_unset=True).items():
        if value is None and field in _NOT_NULLABLE:
            continue
        setattr(user, field, value)
    db.add(user)
    db.commit()
    return _me(db, user)


@router.get("/stats", response_model=MyStats)
def my_stats(user: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    """The profile's attendance panels: bolos so far this year and validated rehearsals."""
    today = clock.today()
    start = today.replace(month=1, day=1)
    # Bolos that already took place this year (cancelled ones don't count for anyone)
    bolos = (Event.kind == "bolo", Event.status == "open", Event.event_date >= start,
             Event.event_date <= today)
    total = db.scalar(select(func.count()).select_from(Event).where(*bolos))
    went = db.scalar(
        select(func.count())
        .select_from(Event)
        .join(EventAttendee, EventAttendee.event_id == Event.id)
        .where(*bolos, EventAttendee.user_id == user.id)
    )
    attended = music.attendance_counts(db, today.year).get(user.id, 0)
    minimum = music.MIN_REHEARSALS_PER_YEAR
    return MyStats(
        year=today.year,
        rehearsals_attended=attended,
        rehearsals_minimum=minimum,
        rehearsals_missing=max(0, minimum - attended),
        bolos_attended=went,
        bolos_total=total,
    )
