import uuid
from datetime import UTC, date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.auth import CurrentUser
from app.core.permissions import MusicDirector
from app.db import get_db
from app.models import Profile, Rehearsal, RehearsalSignup
from app.schemas.music import (
    AttendanceSet,
    MyRehearsal,
    RehearsalAttendee,
    RehearsalCreate,
    RehearsalOut,
    RehearsalUpdate,
    RollCallOut,
    RollCallPerson,
    Seats,
    WalkIn,
)
from app.services import music
from app.services.email import deliver
from app.services.notifications import rehearsal_cancelled_pushes
from app.services.push import PushSender, get_push_sender

router = APIRouter(prefix="/rehearsals", tags=["rehearsals"])
Db = Annotated[Session, Depends(get_db)]
Pusher = Annotated[PushSender, Depends(get_push_sender)]


# --- helpers -----------------------------------------------------------------------------------


def _get(db: Session, rehearsal_id: uuid.UUID, *, lock: bool = False) -> Rehearsal:
    stmt = select(Rehearsal).where(Rehearsal.id == rehearsal_id)
    if lock:
        # One sign-up at a time per day, so two people can never take the same last seat
        stmt = stmt.with_for_update()
    rehearsal = db.scalar(stmt)
    if rehearsal is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Rehearsal not found")
    return rehearsal


def _is_past(rehearsal: Rehearsal) -> bool:
    return rehearsal.rehearsal_date < clock.today()


def _context(db: Session) -> tuple[dict, set, set]:
    """Yearly attendance, "bon nivell" marks and directors, loaded once per request."""
    return (
        music.attendance_counts(db, clock.today().year),
        music.good_level_ids(db),
        music.director_ids(db),
    )


def _my_status(rehearsal: Rehearsal, signup: RehearsalSignup | None) -> str:
    if signup is None:
        return "none"
    if not _is_past(rehearsal):
        return "going"
    if rehearsal.validated_at is None:
        return "pending_validation"
    return "attended" if signup.attended else "absent"


def _out(db: Session, rehearsal: Rehearsal, me: Profile, ctx: tuple[dict, set, set]) -> RehearsalOut:
    counts, good, directors = ctx
    profiles = music.signed_up_profiles(db, rehearsal)
    occ = music.occupancy(profiles, counts, good, directors)
    mine = db.get(RehearsalSignup, (rehearsal.id, me.id))
    signed = any(p.id == me.id for p in profiles)

    if rehearsal.cancelled_at is not None:
        state = "cancelled"
    elif signed:
        state = "going"
    elif _is_past(rehearsal):
        state = "closed"
    else:
        state = music.seat_state(me, occ, music.has_priority(me, counts, good), me.id in directors)

    return RehearsalOut(
        id=rehearsal.id,
        rehearsal_date=rehearsal.rehearsal_date,
        start_time=rehearsal.start_time,
        location=rehearsal.location,
        is_past=_is_past(rehearsal),
        validated=rehearsal.validated_at is not None,
        cancelled=rehearsal.cancelled_at is not None,
        count=occ.total,
        seats=Seats(
            general_filled=occ.general_filled,
            reserved_filled=occ.reserved_filled,
            supporter_filled=occ.supporter_filled,
            director_filled=occ.director,
        ),
        attendees=[
            RehearsalAttendee(
                id=p.id, first_name=p.first_name, last_name=p.last_name, member_type=p.member_type
            )
            for p in profiles
        ],
        me=MyRehearsal(state=state, status=_my_status(rehearsal, mine if signed else None)),
    )


def _invalidate(rehearsal: Rehearsal) -> None:
    """Any change to the list sends it back to "pending validation"."""
    rehearsal.validated_at = None


def _sign_up(db: Session, rehearsal: Rehearsal, person: Profile) -> None:
    """Apply the seat rules for `person` and sign them up. The caller holds the row lock."""
    if rehearsal.cancelled_at is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "rehearsal_cancelled")
    if db.get(RehearsalSignup, (rehearsal.id, person.id)) is not None:
        return  # already in: nothing to do
    counts, good, directors = _context(db)
    occ = music.occupancy(music.signed_up_profiles(db, rehearsal), counts, good, directors)
    state = music.seat_state(
        person, occ, music.has_priority(person, counts, good), person.id in directors
    )
    if state != "open":
        raise HTTPException(status.HTTP_409_CONFLICT, f"rehearsal_{state}")
    db.add(RehearsalSignup(rehearsal_id=rehearsal.id, user_id=person.id))
    _invalidate(rehearsal)


def _active_member(db: Session, user_id: uuid.UUID) -> Profile:
    person = db.get(Profile, user_id)
    if person is None or not person.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Active member not found")
    return person


# --- everybody -----------------------------------------------------------------------------------


@router.get("", response_model=list[RehearsalOut])
def list_rehearsals(
    user: CurrentUser,
    db: Db,
    when: Literal["upcoming", "past", "all"] = "upcoming",
    date_from: date | None = None,
    date_to: date | None = None,
):
    today = clock.today()
    stmt = select(Rehearsal)
    if when == "upcoming":
        stmt = stmt.where(Rehearsal.rehearsal_date >= today)
    elif when == "past":
        stmt = stmt.where(Rehearsal.rehearsal_date < today)
    if date_from:
        stmt = stmt.where(Rehearsal.rehearsal_date >= date_from)
    if date_to:
        stmt = stmt.where(Rehearsal.rehearsal_date <= date_to)
    order = Rehearsal.rehearsal_date.desc() if when == "past" else Rehearsal.rehearsal_date
    ctx = _context(db)
    return [_out(db, r, user, ctx) for r in db.scalars(stmt.order_by(order, Rehearsal.start_time))]


@router.put("/{rehearsal_id}/signup", response_model=RehearsalOut)
def sign_up(rehearsal_id: uuid.UUID, user: CurrentUser, db: Db):
    rehearsal = _get(db, rehearsal_id, lock=True)
    if _is_past(rehearsal):
        raise HTTPException(status.HTTP_409_CONFLICT, "rehearsal_closed")
    _sign_up(db, rehearsal, user)
    db.commit()
    return _out(db, rehearsal, user, _context(db))


@router.delete("/{rehearsal_id}/signup", response_model=RehearsalOut)
def cancel_signup(rehearsal_id: uuid.UUID, user: CurrentUser, db: Db):
    rehearsal = _get(db, rehearsal_id, lock=True)
    if _is_past(rehearsal):
        raise HTTPException(status.HTTP_409_CONFLICT, "rehearsal_closed")
    signup = db.get(RehearsalSignup, (rehearsal.id, user.id))
    if signup is not None:
        db.delete(signup)
        _invalidate(rehearsal)
        db.commit()
    return _out(db, rehearsal, user, _context(db))


# --- music directors -----------------------------------------------------------------------------


@router.post("", response_model=RehearsalOut, status_code=status.HTTP_201_CREATED)
def create_rehearsal(body: RehearsalCreate, director: MusicDirector, db: Db):
    rehearsal = Rehearsal(
        rehearsal_date=body.rehearsal_date,
        start_time=body.start_time,
        location=body.location.strip(),
        created_by=director.id,
    )
    db.add(rehearsal)
    db.commit()
    return _out(db, rehearsal, director, _context(db))


@router.patch("/{rehearsal_id}", response_model=RehearsalOut)
def update_rehearsal(
    rehearsal_id: uuid.UUID, body: RehearsalUpdate, director: MusicDirector, db: Db
):
    rehearsal = _get(db, rehearsal_id)
    if rehearsal.validated_at is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "rehearsal_validated")
    for field, value in body.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(rehearsal, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    return _out(db, rehearsal, director, _context(db))


@router.put("/{rehearsal_id}/cancel", response_model=RehearsalOut)
def cancel_rehearsal(
    rehearsal_id: uuid.UUID,
    director: MusicDirector,
    db: Db,
    background: BackgroundTasks,
    pusher: Pusher,
):
    rehearsal = _get(db, rehearsal_id, lock=True)
    if rehearsal.validated_at is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "rehearsal_validated")
    if rehearsal.cancelled_at is None:
        rehearsal.cancelled_at = datetime.now(UTC)
        db.commit()
        if not _is_past(rehearsal):
            deliver(background, pusher, rehearsal_cancelled_pushes(db, rehearsal))
    return _out(db, rehearsal, director, _context(db))


@router.delete("/{rehearsal_id}/cancel", response_model=RehearsalOut)
def reopen_rehearsal(rehearsal_id: uuid.UUID, director: MusicDirector, db: Db):
    rehearsal = _get(db, rehearsal_id, lock=True)
    if rehearsal.cancelled_at is not None:
        rehearsal.cancelled_at = None
        db.commit()
    return _out(db, rehearsal, director, _context(db))


@router.delete("/{rehearsal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_rehearsal(rehearsal_id: uuid.UUID, _director: MusicDirector, db: Db):
    rehearsal = _get(db, rehearsal_id)
    if rehearsal.validated_at is not None:
        # A validated day already counts towards people's yearly minimum
        raise HTTPException(status.HTTP_409_CONFLICT, "rehearsal_validated")
    db.delete(rehearsal)
    db.commit()


@router.put("/{rehearsal_id}/signups/{user_id}", response_model=RehearsalOut)
def director_sign_up(
    rehearsal_id: uuid.UUID, user_id: uuid.UUID, director: MusicDirector, db: Db
):
    """Before the rehearsal a director can sign anyone up. The same seat rules apply."""
    rehearsal = _get(db, rehearsal_id, lock=True)
    if _is_past(rehearsal):
        raise HTTPException(status.HTTP_409_CONFLICT, "rehearsal_closed")
    _sign_up(db, rehearsal, _active_member(db, user_id))
    db.commit()
    return _out(db, rehearsal, director, _context(db))


@router.delete("/{rehearsal_id}/signups/{user_id}", response_model=RehearsalOut)
def director_remove(rehearsal_id: uuid.UUID, user_id: uuid.UUID, director: MusicDirector, db: Db):
    rehearsal = _get(db, rehearsal_id, lock=True)
    if _is_past(rehearsal):
        raise HTTPException(status.HTTP_409_CONFLICT, "rehearsal_closed")
    signup = db.get(RehearsalSignup, (rehearsal.id, user_id))
    if signup is not None:
        db.delete(signup)
        _invalidate(rehearsal)
        db.commit()
    return _out(db, rehearsal, director, _context(db))


def _roll_call(db: Session, rehearsal: Rehearsal, director: Profile) -> RollCallOut:
    ctx = _context(db)
    counts, good, _directors = ctx
    rows = db.scalars(
        select(RehearsalSignup).where(RehearsalSignup.rehearsal_id == rehearsal.id)
    )
    signups = {s.user_id: s for s in rows}
    people = [
        RollCallPerson(
            id=p.id,
            first_name=p.first_name,
            last_name=p.last_name,
            member_type=p.member_type,
            priority=music.has_priority(p, counts, good),
            attended=signups[p.id].attended,
            walk_in=signups[p.id].walk_in,
        )
        for p in music.signed_up_profiles(db, rehearsal)
    ]
    return RollCallOut(
        rehearsal=_out(db, rehearsal, director, ctx),
        people=people,
        came=sum(1 for p in people if p.attended is True),
        absent=sum(1 for p in people if p.attended is False),
        pending=sum(1 for p in people if p.attended is None),
    )


@router.get("/{rehearsal_id}/roll-call", response_model=RollCallOut)
def roll_call(rehearsal_id: uuid.UUID, director: MusicDirector, db: Db):
    return _roll_call(db, _get(db, rehearsal_id), director)


def _ensure_started(rehearsal: Rehearsal) -> None:
    if rehearsal.cancelled_at is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "rehearsal_cancelled")
    if rehearsal.rehearsal_date > clock.today():
        raise HTTPException(status.HTTP_409_CONFLICT, "rehearsal_not_started")


@router.put("/{rehearsal_id}/signups/{user_id}/attendance", response_model=RollCallOut)
def set_attendance(
    rehearsal_id: uuid.UUID,
    user_id: uuid.UUID,
    body: AttendanceSet,
    director: MusicDirector,
    db: Db,
):
    rehearsal = _get(db, rehearsal_id, lock=True)
    _ensure_started(rehearsal)
    signup = db.get(RehearsalSignup, (rehearsal.id, user_id))
    if signup is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not signed up")
    signup.attended = body.attended
    _invalidate(rehearsal)
    db.commit()
    return _roll_call(db, rehearsal, director)


@router.post("/{rehearsal_id}/walk-ins", response_model=RollCallOut)
def add_walk_in(rehearsal_id: uuid.UUID, body: WalkIn, director: MusicDirector, db: Db):
    """Someone showed up without signing up. Allowed even when the day is full."""
    rehearsal = _get(db, rehearsal_id, lock=True)
    _ensure_started(rehearsal)
    person = _active_member(db, body.user_id)
    signup = db.get(RehearsalSignup, (rehearsal.id, person.id))
    if signup is None:
        db.add(
            RehearsalSignup(
                rehearsal_id=rehearsal.id, user_id=person.id, attended=True, walk_in=True
            )
        )
    else:
        signup.attended = True
    _invalidate(rehearsal)
    db.commit()
    return _roll_call(db, rehearsal, director)


@router.post("/{rehearsal_id}/validate", response_model=RollCallOut)
def validate(rehearsal_id: uuid.UUID, director: MusicDirector, db: Db):
    rehearsal = _get(db, rehearsal_id, lock=True)
    _ensure_started(rehearsal)
    current = _roll_call(db, rehearsal, director)
    if current.pending:
        # Everyone listed must be marked: unmarked people would silently count as absent
        raise HTTPException(status.HTTP_409_CONFLICT, "pending_attendance")
    rehearsal.validated_at = datetime.now(UTC)
    db.commit()
    return _roll_call(db, rehearsal, director)
