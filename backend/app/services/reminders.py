from datetime import date, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.settings import get_settings
from app.emails.dates import hhmm, long_date
from app.emails.render import render, single_line
from app.models import Profile, Rehearsal, RehearsalSignup, ReminderLog
from app.services.email import EmailSender, Message
from app.services.push import PushMessage, PushSender


def send_rehearsal_reminders(
    db: Session, sender: EmailSender, today: date, push: PushSender | None = None
) -> int:
    """Email everybody signed up to tomorrow's rehearsal. Returns how many were sent.

    Each of them also gets a push notification when a push sender is given.

    Safe to run twice (or from two server instances): each person is logged first and
    never emailed again for the same day. Members who switched the reminders off, or
    were deactivated, get nothing.
    """
    settings = get_settings()
    base = settings.frontend_url.rstrip("/")
    tomorrow = today + timedelta(days=1)
    messages: list[Message] = []
    pushes: list[PushMessage] = []

    for rehearsal in db.scalars(select(Rehearsal).where(
            Rehearsal.rehearsal_date == tomorrow, Rehearsal.cancelled_at.is_(None)
        )):
        logged = db.scalars(select(ReminderLog).where(ReminderLog.rehearsal_id == rehearsal.id))
        logs = {log.user_id: log for log in logged}
        people = db.scalars(
            select(Profile)
            .join(RehearsalSignup, RehearsalSignup.user_id == Profile.id)
            .where(
                RehearsalSignup.rehearsal_id == rehearsal.id,
                Profile.is_active.is_(True),
                or_(Profile.notify_rehearsals.is_(True), Profile.push_rehearsals.is_(True)),
            )
        )
        for person in people:
            log = logs.get(person.id)
            by_email = person.notify_rehearsals and not (log and log.email_sent)
            by_push = push is not None and person.push_rehearsals and not (log and log.push_sent)
            if not (by_email or by_push):
                continue
            if log is None:
                log = ReminderLog(
                    rehearsal_id=rehearsal.id, user_id=person.id, email_sent=False, push_sent=False
                )
                db.add(log)
            data = long_date(rehearsal.rehearsal_date)
            if by_email:
                html = render(
                    "4-recordatori-assaig.html",
                    nom=person.first_name,
                    data=data,
                    hora=hhmm(rehearsal.start_time),
                    lloc=rehearsal.location or "Per confirmar",
                    logo_url=settings.email_logo_url,
                    url=f"{base}/assajos",
                    prefs_url=f"{base}/perfil",
                )
                subject = single_line(f"Demà tens assaig · {data}")
                messages.append(Message(person.email, subject, html))
                log.email_sent = True
            if by_push:
                pushes.append(
                    PushMessage(
                        person.id,
                        "Demà tens assaig",
                        f"{data} · {hhmm(rehearsal.start_time)}",
                        "/assajos",
                    )
                )
                log.push_sent = True

    # Logged before sending: a crash can lose a reminder but never send it twice
    db.commit()
    sender.send(messages)
    if push is not None:
        push.send(pushes)
    return len(messages)
