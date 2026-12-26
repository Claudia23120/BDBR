import logging
import uuid
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.birthdays import visible_birthdays
from app.core import clock
from app.core.auth import AdminUser, CurrentUser
from app.db import get_db
from app.models import Event, EventAttendee, EventResponsible, EventScheduleItem, Profile
from app.schemas.events import (
    AttendanceOptions,
    AttendeeOut,
    EventCreate,
    EventDetail,
    EventKind,
    EventSummary,
    EventUpdate,
    FileOut,
    PersonOut,
    ScheduleItem,
)
from app.services.email import EmailSender, deliver, get_email_sender
from app.services.ics import build_calendar
from app.services.notifications import (
    event_changed_messages,
    event_changed_pushes,
    event_created_messages,
    event_created_pushes,
    snapshot,
)
from app.services.push import PushSender, get_push_sender
from app.services.storage import Storage, get_optional_storage

logger = logging.getLogger(__name__)
router = APIRouter(tags=["events"])
Db = Annotated[Session, Depends(get_db)]
Sender = Annotated[EmailSender, Depends(get_email_sender)]
Pusher = Annotated[PushSender, Depends(get_push_sender)]


# --- helpers ---------------------------------------------------------------------------------


def _get_event(db: Session, event_id: uuid.UUID) -> Event:
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    return event


def _is_past(event: Event) -> bool:
    return event.event_date < clock.today()


def _summaries(db: Session, events: list[Event], me_id: uuid.UUID) -> list[EventSummary]:
    ids = [e.id for e in events]
    counts: dict[uuid.UUID, int] = {}
    mine: dict[uuid.UUID, EventAttendee] = {}
    if ids:
        rows = db.execute(
            select(EventAttendee.event_id, func.count())
            .where(EventAttendee.event_id.in_(ids))
            .group_by(EventAttendee.event_id)
        ).all()
        counts = {event_id: n for event_id, n in rows}
        mine = {
            row.event_id: row
            for row in db.scalars(
                select(EventAttendee).where(
                    EventAttendee.event_id.in_(ids), EventAttendee.user_id == me_id
                )
            )
        }
    return [
        EventSummary(
            id=e.id,
            kind=e.kind,
            title=e.title,
            description=e.description,
            location=e.location,
            event_date=e.event_date,
            start_time=e.start_time,
            end_time=e.end_time,
            status=e.status,
            is_past=_is_past(e),
            attendee_count=counts.get(e.id, 0),
            me_attending=e.id in mine,
            me_brings_car=e.id in mine and mine[e.id].brings_car,
            me_wants_spoken_dance=e.id in mine and mine[e.id].wants_spoken_dance,
        )
        for e in events
    ]


def _detail(db: Session, event: Event, me_id: uuid.UUID) -> EventDetail:
    summary = _summaries(db, [event], me_id)[0]
    attendees = db.execute(
        select(Profile, EventAttendee)
        .join(EventAttendee, EventAttendee.user_id == Profile.id)
        .where(EventAttendee.event_id == event.id)
        .order_by(EventAttendee.created_at, Profile.first_name)
    ).all()
    return EventDetail(
        **summary.model_dump(),
        meeting_point=event.meeting_point,
        agenda=[line.strip() for line in (event.agenda or "").splitlines() if line.strip()],
        responsibles=[PersonOut.model_validate(r.user) for r in event.responsibles],
        schedule=[ScheduleItem.model_validate(item) for item in event.schedule],
        attendees=[
            AttendeeOut(
                id=p.id,
                first_name=p.first_name,
                last_name=p.last_name,
                member_type=p.member_type,
                brings_car=a.brings_car,
                wants_spoken_dance=a.wants_spoken_dance,
            )
            for p, a in attendees
        ],
        files=[
            FileOut(
                id=f.id,
                filename=f.filename,
                size_bytes=f.size_bytes,
                content_type=f.content_type,
                uploaded_by_name=f.uploader.full_name if f.uploader else None,
                created_at=f.created_at,
            )
            for f in event.files
            if f.status == "ready"
        ],
    )


def _load_responsibles(db: Session, ids: list[uuid.UUID]) -> list[uuid.UUID]:
    unique = list(dict.fromkeys(ids))
    if not unique:
        return []
    valid = set(
        db.scalars(
            select(Profile.id).where(
                Profile.id.in_(unique),
                Profile.is_active.is_(True),
                Profile.member_type == "titular",
            )
        )
    )
    if len(valid) != len(unique):
        raise HTTPException(
            422, "Responsibles must be active titular members"
        )
    return unique


def _set_responsibles(event: Event, ids: list[uuid.UUID]) -> None:
    event.responsibles = [EventResponsible(user_id=user_id) for user_id in ids]


def _set_schedule(event: Event, items: list[ScheduleItem]) -> None:
    event.schedule = [
        EventScheduleItem(position=i, time=item.time, text=item.text)
        for i, item in enumerate(sorted(items, key=lambda item: item.time))
    ]


# --- queries ---------------------------------------------------------------------------------


def _query(
    db: Session,
    *,
    kind: EventKind | None,
    when: Literal["upcoming", "past", "all"],
    date_from: date | None,
    date_to: date | None,
) -> list[Event]:
    stmt = select(Event)
    if kind:
        stmt = stmt.where(Event.kind == kind)
    if date_from:
        stmt = stmt.where(Event.event_date >= date_from)
    if date_to:
        stmt = stmt.where(Event.event_date <= date_to)
    today = clock.today()
    if when == "upcoming":
        stmt = stmt.where(Event.event_date >= today)
    elif when == "past":
        stmt = stmt.where(Event.event_date < today)
    descending = when == "past"
    order = (Event.event_date.desc(),) if descending else (Event.event_date, Event.start_time)
    return list(db.scalars(stmt.order_by(*order)))


@router.get("/events", response_model=list[EventSummary])
def list_events(
    user: CurrentUser,
    db: Db,
    kind: EventKind | None = None,
    when: Literal["upcoming", "past", "all"] = "all",
    date_from: date | None = None,
    date_to: date | None = None,
):
    events = _query(db, kind=kind, when=when, date_from=date_from, date_to=date_to)
    return _summaries(db, events, user.id)


@router.get("/events/{event_id}", response_model=EventDetail)
def read_event(event_id: uuid.UUID, user: CurrentUser, db: Db):
    return _detail(db, _get_event(db, event_id), user.id)


@router.get("/events/{event_id}/ics")
def event_ics(event_id: uuid.UUID, _user: CurrentUser, db: Db):
    event = _get_event(db, event_id)
    return _ics_response(build_calendar([event]), "bdbr-event.ics")


@router.get("/calendar.ics")
def calendar_ics(
    _user: CurrentUser,
    db: Db,
    date_from: date | None = None,
    date_to: date | None = None,
    kind: EventKind | None = None,
    birthdays: bool = False,
):
    events = _query(db, kind=kind, when="all", date_from=date_from, date_to=date_to)
    # Birthdays only make sense for a bounded range (the month the calendar shows)
    extra = (
        visible_birthdays(db, date_from, date_to) if birthdays and date_from and date_to else []
    )
    return _ics_response(build_calendar(events, extra), "bdbr-calendar.ics")


def _ics_response(body: str, filename: str) -> Response:
    return Response(
        body,
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# --- admin: create / edit / delete -----------------------------------------------------------


@router.post("/events", response_model=EventDetail, status_code=status.HTTP_201_CREATED)
def create_event(
    body: EventCreate,
    admin: AdminUser,
    db: Db,
    background: BackgroundTasks,
    sender: Sender,
    pusher: Pusher,
):
    is_bolo = body.kind == "bolo"
    event = Event(
        kind=body.kind,
        title=body.title.strip(),
        description=body.description,
        location=body.location,
        event_date=body.event_date,
        start_time=body.start_time,
        end_time=body.end_time,
        # Bolo-only and meeting-only fields are dropped for the other kind
        meeting_point=body.meeting_point if is_bolo else None,
        agenda=None if is_bolo else body.agenda,
        created_by=admin.id,
    )
    if is_bolo:
        _set_responsibles(event, _load_responsibles(db, body.responsible_ids))
        _set_schedule(event, body.schedule)
    db.add(event)
    db.commit()
    if body.notify:
        # Built now (cheap), sent after the response so creating never waits on the mail provider
        deliver(background, sender, event_created_messages(db, event))
        deliver(background, pusher, event_created_pushes(db, event))
    return _detail(db, event, admin.id)


@router.patch("/events/{event_id}", response_model=EventDetail)
def update_event(
    event_id: uuid.UUID,
    body: EventUpdate,
    admin: AdminUser,
    db: Db,
    background: BackgroundTasks,
    sender: Sender,
    pusher: Pusher,
):
    event = _get_event(db, event_id)
    before = snapshot(event)
    changes = body.model_dump(exclude_unset=True)
    responsible_ids = changes.pop("responsible_ids", None)
    schedule = changes.pop("schedule", None)

    for field in ("title", "event_date", "status", "description", "location"):
        if field in changes and changes[field] is None:
            changes.pop(field)  # non-nullable columns ignore an explicit null
    is_bolo = event.kind == "bolo"
    if not is_bolo:
        changes.pop("meeting_point", None)
    else:
        changes.pop("agenda", None)
    for field, value in changes.items():
        setattr(event, field, value.strip() if field == "title" else value)

    if is_bolo and responsible_ids is not None:
        _set_responsibles(event, _load_responsibles(db, responsible_ids))
    if is_bolo and schedule is not None:
        _set_schedule(event, [ScheduleItem(**item) for item in schedule])
    db.commit()
    if snapshot(event) != before:
        deliver(background, sender, event_changed_messages(db, event))
        deliver(background, pusher, event_changed_pushes(db, event))
    return _detail(db, event, admin.id)


@router.delete("/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: uuid.UUID,
    _admin: AdminUser,
    db: Db,
    storage: Annotated[Storage | None, Depends(get_optional_storage)],
):
    event = _get_event(db, event_id)
    keys = [f.storage_key for f in event.files]
    db.delete(event)
    db.commit()
    # Best effort: the rows are gone, so a failure here only leaves orphan objects.
    for key in keys if storage else []:
        try:
            storage.delete(key)
        except Exception:
            logger.warning("Could not delete %s from storage", key)


# --- attendance ------------------------------------------------------------------------------


def _set_attendance(
    db: Session,
    event: Event,
    user_id: uuid.UUID,
    attending: bool,
    options: AttendanceOptions | None = None,
) -> None:
    """Sign up or leave. Options only change when given, so a bare PUT keeps earlier choices."""
    existing = db.get(EventAttendee, (event.id, user_id))
    if attending and existing is None:
        db.add(
            EventAttendee(
                event_id=event.id,
                user_id=user_id,
                brings_car=options.brings_car if options else False,
                wants_spoken_dance=options.wants_spoken_dance if options else False,
            )
        )
    elif attending and options is not None:
        existing.brings_car = options.brings_car
        existing.wants_spoken_dance = options.wants_spoken_dance
    elif not attending and existing is not None:
        db.delete(existing)
    db.commit()


@router.put("/events/{event_id}/attendance", response_model=EventDetail)
def join_event(
    event_id: uuid.UUID, user: CurrentUser, db: Db, options: AttendanceOptions | None = None
):
    event = _get_event(db, event_id)
    _ensure_self_service_open(event)
    _set_attendance(db, event, user.id, True, options)
    return _detail(db, event, user.id)


@router.delete("/events/{event_id}/attendance", response_model=EventDetail)
def leave_event(event_id: uuid.UUID, user: CurrentUser, db: Db):
    event = _get_event(db, event_id)
    _ensure_self_service_open(event)
    _set_attendance(db, event, user.id, False)
    return _detail(db, event, user.id)


def _ensure_self_service_open(event: Event) -> None:
    """Members change their own sign-up only before the event; admins can fix it afterwards."""
    if event.status == "cancelled":
        raise HTTPException(status.HTTP_409_CONFLICT, "Event is cancelled")
    if _is_past(event):
        raise HTTPException(status.HTTP_409_CONFLICT, "Event already took place")


@router.put("/events/{event_id}/attendees/{user_id}", response_model=EventDetail)
def admin_add_attendee(event_id: uuid.UUID, user_id: uuid.UUID, admin: AdminUser, db: Db):
    event = _get_event(db, event_id)
    target = db.get(Profile, user_id)
    if target is None or not target.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Active member not found")
    _set_attendance(db, event, user_id, True)
    return _detail(db, event, admin.id)


@router.delete("/events/{event_id}/attendees/{user_id}", response_model=EventDetail)
def admin_remove_attendee(event_id: uuid.UUID, user_id: uuid.UUID, admin: AdminUser, db: Db):
    event = _get_event(db, event_id)
    _set_attendance(db, event, user_id, False)
    return _detail(db, event, admin.id)


