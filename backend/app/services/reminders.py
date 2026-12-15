from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.settings import get_settings
from app.emails.dates import hhmm, long_date
from app.emails.render import render, single_line
from app.models import Profile, Rehearsal, RehearsalSignup, ReminderLog
from app.services.email import EmailSender, Message


def send_rehearsal_reminders(db: Session, sender: EmailSender, today: date) -> int:
    """Email everybody signed up to tomorrow's rehearsal. Returns how many were sent.

    Safe to run twice (or from two server instances): each person is logged first and
    never emailed again for the same day. Members who switched the reminders off, or
    were deactivated, get nothing.
    """
    settings = get_settings()
    base = settings.frontend_url.rstrip("/")
    tomorrow = today + timedelta(days=1)
    messages: list[Message] = []

    for rehearsal in db.scalars(select(Rehearsal).where(Rehearsal.rehearsal_date == tomorrow)):
        already = set(
            db.scalars(select(ReminderLog.user_id).where(ReminderLog.rehearsal_id == rehearsal.id))
        )
        people = db.scalars(
            select(Profile)
            .join(RehearsalSignup, RehearsalSignup.user_id == Profile.id)
            .where(
                RehearsalSignup.rehearsal_id == rehearsal.id,
                Profile.is_active.is_(True),
                Profile.notify_rehearsals.is_(True),
            )
        )
        for person in people:
            if person.id in already:
                continue
            data = long_date(rehearsal.rehearsal_date)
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
            messages.append(Message(person.email, single_line(f"Demà tens assaig · {data}"), html))
            db.add(ReminderLog(rehearsal_id=rehearsal.id, user_id=person.id))

    # Logged before sending: a crash can lose a reminder but never send it twice
    db.commit()
    sender.send(messages)
    return len(messages)
