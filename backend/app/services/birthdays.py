from collections.abc import Iterator
from datetime import date

from app.models import Profile

MAX_RANGE_DAYS = 400


def occurrence(birth: date, year: int) -> date:
    """The birthday in a given year; 29 February falls on the 28th in common years."""
    try:
        return birth.replace(year=year)
    except ValueError:
        return date(year, 2, 28)


def birthdays_between(
    profiles: list[Profile], date_from: date, date_to: date
) -> Iterator[tuple[Profile, date]]:
    """Each (member, date) whose birthday falls inside the range, sorted by date."""
    found = []
    for profile in profiles:
        if profile.birth_date is None:
            continue
        for year in range(date_from.year, date_to.year + 1):
            day = occurrence(profile.birth_date, year)
            if date_from <= day <= date_to:
                found.append((day, profile.first_name, profile))
    for day, _, profile in sorted(found, key=lambda item: (item[0], item[1])):
        yield profile, day
