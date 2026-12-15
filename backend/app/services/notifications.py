"""Who gets which email, and what it says. Pure functions: they only build messages."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.settings import get_settings
from app.emails.dates import hhmm, long_date, time_range
from app.emails.render import agenda_html, render, single_line
from app.models import Event, EventAttendee, Profile, Rehearsal, RehearsalSignup
from app.services.email import Message
from app.services.push import PushMessage

TBC = "Per confirmar"
# Changes members must be told about. Description, schedule, files... are not worth an email.
NOTABLE_FIELDS = (
    "title",
    "event_date",
    "start_time",
    "end_time",
    "location",
    "meeting_point",
    "status",
)


def snapshot(event: Event) -> dict:
    return {field: getattr(event, field) for field in NOTABLE_FIELDS}


def _common(event: Event, profile: Profile) -> dict:
    settings = get_settings()
    base = settings.frontend_url.rstrip("/")
    path = "bolos" if event.kind == "bolo" else "reunions"
    return {
        "nom": profile.first_name,
        "titol": event.title,
        "data": long_date(event.event_date),
        "lloc": event.location or TBC,
        "logo_url": settings.email_logo_url,
        "url": f"{base}/{path}/{event.id}",
        "prefs_url": f"{base}/perfil",
    }


def _recipients(db: Session, *, preference: str, only_attending: Event | None = None):
    stmt = select(Profile).where(Profile.is_active.is_(True), getattr(Profile, preference))
    if only_attending is not None:
        stmt = stmt.join(EventAttendee, EventAttendee.user_id == Profile.id).where(
            EventAttendee.event_id == only_attending.id
        )
    return list(db.scalars(stmt.order_by(Profile.first_name)))


def event_created_messages(db: Session, event: Event) -> list[Message]:
    is_bolo = event.kind == "bolo"
    messages = []
    for profile in _recipients(db, preference="notify_bolos" if is_bolo else "notify_meetings"):
        context = _common(event, profile)
        if is_bolo:
            subject = f"Nou bolo: {event.title} · {context['data']}"
            html = render(
                "2-bolo-nou.html",
                **context,
                convocatoria=time_range(event.start_time, event.end_time) or TBC,
                punt_trobada=event.meeting_point or TBC,
                descripcio=event.description[:400],
            )
        else:
            subject = f"Nova reunió: {event.title} · {context['data']}"
            html = render(
                "3-reunio-nova.html",
                **context,
                hora_inici=hhmm(event.start_time) or TBC,
                hora_fi=hhmm(event.end_time) if event.start_time else "",
                ordre_del_dia=bool(event.agenda and event.agenda.strip()),
                ordre_del_dia_html=agenda_html(event.agenda),
            )
        messages.append(Message(profile.email, single_line(subject), html))
    return messages


def event_changed_messages(db: Session, event: Event) -> list[Message]:
    """Bolos only: tells the people signed up that the bolo changed or was cancelled."""
    if event.kind != "bolo":
        return []
    messages = []
    for profile in _recipients(db, preference="notify_bolos", only_attending=event):
        context = _common(event, profile)
        html = render(
            "6-canvi-bolo.html",
            **context,
            convocatoria=time_range(event.start_time, event.end_time) or TBC,
            punt_trobada=event.meeting_point or TBC,
            cancellat=event.status == "cancelled",
        )
        messages.append(Message(profile.email, single_line(f"Canvi al bolo: {event.title}"), html))
    return messages


# --- push notifications: the same people as the emails, a shorter text ---------------------------


def _event_path(event: Event) -> str:
    return f"/{'bolos' if event.kind == 'bolo' else 'reunions'}/{event.id}"


def event_created_pushes(db: Session, event: Event) -> list[PushMessage]:
    is_bolo = event.kind == "bolo"
    label = "Nou bolo" if is_bolo else "Nova reunió"
    body = f"{long_date(event.event_date)} · {event.location or TBC}"
    return [
        PushMessage(p.id, f"{label}: {event.title}", body, _event_path(event))
        for p in _recipients(db, preference="notify_bolos" if is_bolo else "notify_meetings")
    ]


def event_changed_pushes(db: Session, event: Event) -> list[PushMessage]:
    if event.kind != "bolo":
        return []
    cancelled = event.status == "cancelled"
    title = f"{'Bolo cancel·lat' if cancelled else 'Canvi al bolo'}: {event.title}"
    body = long_date(event.event_date)
    return [
        PushMessage(p.id, title, body, _event_path(event))
        for p in _recipients(db, preference="notify_bolos", only_attending=event)
    ]


def rehearsal_cancelled_pushes(db: Session, rehearsal: Rehearsal) -> list[PushMessage]:
    people = db.scalars(
        select(Profile)
        .join(RehearsalSignup, RehearsalSignup.user_id == Profile.id)
        .where(
            RehearsalSignup.rehearsal_id == rehearsal.id,
            Profile.is_active.is_(True),
            Profile.notify_rehearsals.is_(True),
        )
    )
    body = f"{long_date(rehearsal.rehearsal_date)} · {hhmm(rehearsal.start_time)}"
    return [PushMessage(p.id, "Assaig cancel·lat", body, "/assajos") for p in people]
