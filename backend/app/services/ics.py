from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.core.settings import APP_TIMEZONE, get_settings
from app.models import Event

_DEFAULT_DURATION = timedelta(hours=1)


def _escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def _fold(line: str) -> list[str]:
    """RFC 5545: content lines are folded at 75 octets (continuations start with a space)."""
    out, current = [], ""
    for char in line:
        if len((current + char).encode()) > (75 if not out else 74):
            out.append(current)
            current = char
        else:
            current += char
    out.append(current)
    return [out[0], *(" " + part for part in out[1:])]


def _tz() -> ZoneInfo:
    # Looked up when needed, never at import: a missing time zone must not stop the app starting
    return ZoneInfo(APP_TIMEZONE)


def _utc(day: date, at) -> str:
    local = datetime.combine(day, at, tzinfo=_tz())
    return local.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def _event_lines(event: Event) -> list[str]:
    settings = get_settings()
    lines = ["BEGIN:VEVENT", f"UID:{event.id}@bdbr", f"DTSTAMP:{datetime.now(UTC):%Y%m%dT%H%M%SZ}"]
    if event.start_time:
        start = datetime.combine(event.event_date, event.start_time, tzinfo=_tz())
        end = (
            datetime.combine(event.event_date, event.end_time, tzinfo=_tz())
            if event.end_time and event.end_time > event.start_time
            else start + _DEFAULT_DURATION
        )
        lines += [
            f"DTSTART:{_utc(event.event_date, event.start_time)}",
            f"DTEND:{end.astimezone(UTC):%Y%m%dT%H%M%SZ}",
        ]
    else:
        lines += [
            f"DTSTART;VALUE=DATE:{event.event_date:%Y%m%d}",
            f"DTEND;VALUE=DATE:{event.event_date + timedelta(days=1):%Y%m%d}",
        ]
    lines.append(f"SUMMARY:{_escape(event.title)}")
    place = ", ".join(p for p in (event.meeting_point, event.location) if p)
    if place:
        lines.append(f"LOCATION:{_escape(place)}")
    if event.description:
        lines.append(f"DESCRIPTION:{_escape(event.description)}")
    path = "bolos" if event.kind == "bolo" else "reunions"
    lines.append(f"URL:{settings.frontend_url.rstrip('/')}/{path}/{event.id}")
    if event.status == "cancelled":
        lines.append("STATUS:CANCELLED")
    lines.append("END:VEVENT")
    return lines


def _birthday_lines(profile, day: date) -> list[str]:
    return [
        "BEGIN:VEVENT",
        f"UID:birthday-{profile.id}-{day.year}@bdbr",
        f"DTSTAMP:{datetime.now(UTC):%Y%m%dT%H%M%SZ}",
        f"DTSTART;VALUE=DATE:{day:%Y%m%d}",
        f"DTEND;VALUE=DATE:{day + timedelta(days=1):%Y%m%d}",
        f"SUMMARY:{_escape(f'Aniversari de {profile.first_name} {profile.last_name}')}",
        "END:VEVENT",
    ]


def build_calendar(events: Iterable[Event], birthdays: Iterable[tuple] = ()) -> str:
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//BDBR//Intranet//CA",
        "CALSCALE:GREGORIAN",
        "X-WR-CALNAME:Ball de Diables Revenedors",
    ]
    for event in events:
        lines += _event_lines(event)
    for profile, day in birthdays:
        lines += _birthday_lines(profile, day)
    lines.append("END:VCALENDAR")
    return "\r\n".join(part for line in lines for part in _fold(line)) + "\r\n"
