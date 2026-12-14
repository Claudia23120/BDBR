from datetime import date

import pytest

from app.models import EventAttendee
from app.services.dni import normalize_dni
from tests.helpers import add_event, add_profile, headers


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("12345678Z", "12345678Z"),
        ("12345678-z", "12345678Z"),  # case and hyphen are normalised
        (" 1234 5678 Z ", "12345678Z"),
        ("X1234567L", "X1234567L"),  # NIE
        ("y1234567x", "Y1234567X"),
    ],
)
def test_valid_dni_and_nie(raw, expected):
    assert normalize_dni(raw) == expected


@pytest.mark.parametrize(
    "raw",
    ["12345678A", "1234567Z", "123456789", "ABCDEFGHI", "X1234567A", "W1234567L", ""],
)
def test_invalid_dni_and_nie(raw):
    with pytest.raises(ValueError):
        normalize_dni(raw)


def test_member_saves_and_reads_own_dni_and_birth_date(client, member):
    h = headers(member)
    response = client.patch("/me", json={"dni": "12345678z", "birth_date": "1990-05-17"}, headers=h)
    assert response.status_code == 200
    assert response.json()["dni"] == "12345678Z"
    assert client.get("/me", headers=h).json()["birth_date"] == "1990-05-17"


def test_wrong_control_letter_is_rejected(client, member):
    response = client.patch("/me", json={"dni": "12345678A"}, headers=headers(member))
    assert response.status_code == 422


def test_dni_can_be_cleared(client, member):
    h = headers(member)
    client.patch("/me", json={"dni": "12345678Z"}, headers=h)
    cleared = client.patch("/me", json={"dni": ""}, headers=h)
    assert cleared.status_code == 200 and cleared.json()["dni"] is None


@pytest.mark.parametrize("value", ["1850-01-01", "2999-01-01", "2026-12-14", "not-a-date"])
def test_implausible_birth_dates_are_rejected(client, member, value):
    response = client.patch("/me", json={"birth_date": value}, headers=headers(member))
    assert response.status_code == 422


def test_other_members_cannot_see_dni_or_birthday(client, member, db):
    other = add_profile(db, "Pere", dni="12345678Z", birth_date=date(1990, 5, 17))
    event = add_event(db)
    db.add(EventAttendee(event_id=event.id, user_id=other.id))
    db.commit()
    h = headers(member)
    people = client.get("/members", headers=h).json()
    people += client.get(f"/events/{event.id}", headers=h).json()["attendees"]
    assert len(people) >= 2
    for person in people:
        assert "dni" not in person and "birth_date" not in person


def test_admin_sees_dni_and_birth_date(client, admin, db):
    add_profile(db, "Pere", dni="12345678Z")
    rows = {r["first_name"]: r for r in client.get("/users", headers=headers(admin)).json()}
    assert rows["Pere"]["dni"] == "12345678Z"
