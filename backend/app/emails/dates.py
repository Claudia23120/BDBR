from datetime import date, time

_MONTHS = [
    "gener", "febrer", "març", "abril", "maig", "juny",
    "juliol", "agost", "setembre", "octubre", "novembre", "desembre",
]  # fmt: skip
_WEEKDAYS = ["dilluns", "dimarts", "dimecres", "dijous", "divendres", "dissabte", "diumenge"]


def long_date(day: date) -> str:
    """'Dissabte, 13 de febrer de 2027'. Catalan elides "de" before a vowel ("d'abril")."""
    month = _MONTHS[day.month - 1]
    particle = "d'" if month[0] in "aeiou" else "de "
    return f"{_WEEKDAYS[day.weekday()].capitalize()}, {day.day} {particle}{month} de {day.year}"


def hhmm(value: time | None) -> str:
    return value.strftime("%H:%M") if value else ""


def time_range(start: time | None, end: time | None) -> str:
    if start and end:
        return f"{hhmm(start)} – {hhmm(end)}"
    return hhmm(start)
