from datetime import date

from app.services.birthdays import occurrence
from tests.helpers import add_profile, headers

URL = "/birthdays?date_from={}&date_to={}"


def get(client, who, start, end):
    return client.get(URL.format(start, end), headers=headers(who))


def test_birthdays_require_login(client):
    assert client.get(URL.format("2027-01-01", "2027-01-31")).status_code == 401


def test_lists_birthdays_in_range_with_no_year_or_contact_data(client, member, db):
    add_profile(db, "Anna", birth_date=date(1990, 1, 17), dni="12345678Z", phone="[Telèfon]")
    add_profile(db, "Jordi", birth_date=date(1985, 2, 3))
    rows = get(client, member, "2027-01-01", "2027-01-31").json()
    assert [(r["first_name"], r["date"]) for r in rows] == [("Anna", "2027-01-17")]
    # The response must reveal the day and month only, never the birth year or age
    assert set(rows[0]) == {"id", "first_name", "last_name", "date"}
    assert "1990" not in str(rows)


def test_range_can_span_a_year_boundary_and_is_sorted(client, member, db):
    add_profile(db, "Gener", birth_date=date(1990, 1, 2))
    add_profile(db, "Desembre", birth_date=date(1991, 12, 30))
    rows = get(client, member, "2026-12-20", "2027-01-10").json()
    assert [(r["first_name"], r["date"]) for r in rows] == [
        ("Desembre", "2026-12-30"),
        ("Gener", "2027-01-02"),
    ]


def test_hidden_inactive_and_missing_birthdays_are_left_out(client, member, db):
    add_profile(db, "Amagat", birth_date=date(1990, 1, 10), show_birthday=False)
    add_profile(db, "Baixa", birth_date=date(1990, 1, 11), is_active=False)
    add_profile(db, "SenseData")
    assert get(client, member, "2027-01-01", "2027-01-31").json() == []


def test_leap_day_birthday_falls_on_the_28th_in_common_years(client, member, db):
    assert occurrence(date(1992, 2, 29), 2027) == date(2027, 2, 28)
    assert occurrence(date(1992, 2, 29), 2028) == date(2028, 2, 29)
    add_profile(db, "Bixest", birth_date=date(1992, 2, 29))
    rows = get(client, member, "2027-02-01", "2027-02-28").json()
    assert [r["date"] for r in rows] == ["2027-02-28"]


def test_range_limits(client, member):
    assert get(client, member, "2027-02-01", "2027-01-01").status_code == 422
    assert get(client, member, "2025-01-01", "2027-12-31").status_code == 422


def test_member_can_hide_their_own_birthday(client, member, db):
    me = headers(member)
    client.patch("/me", json={"birth_date": "1990-01-17"}, headers=me)
    assert [r["first_name"] for r in get(client, member, "2027-01-01", "2027-01-31").json()] == [
        "Maria"
    ]
    hidden = client.patch("/me", json={"show_birthday": False}, headers=me).json()
    assert hidden["show_birthday"] is False
    assert get(client, member, "2027-01-01", "2027-01-31").json() == []


def test_month_export_can_include_birthdays_as_all_day_events(client, member, db):
    add_profile(db, "Anna", birth_date=date(1990, 1, 17))
    h = headers(member)
    base = "/calendar.ics?date_from=2027-01-01&date_to=2027-01-31"
    without = client.get(base, headers=h).text
    with_birthdays = client.get(base + "&birthdays=true", headers=h).text
    assert "Aniversari" not in without
    assert "SUMMARY:Aniversari de Anna [Cognom]" in with_birthdays
    assert "DTSTART;VALUE=DATE:20270117" in with_birthdays
    assert "1990" not in with_birthdays
