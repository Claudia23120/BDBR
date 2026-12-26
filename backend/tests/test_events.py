import uuid
from datetime import date, time

from app.models import EventAttendee
from tests.helpers import add_event, add_profile, headers

BOLO = {
    "kind": "bolo",
    "title": "Correfoc de Santa Eulàlia",
    "event_date": "2027-02-13",
    "start_time": "19:30",
    "end_time": "22:00",
    "location": "Barri Gòtic",
    "meeting_point": "Plaça de Sant Jaume",
}


def test_events_require_login(client):
    assert client.get("/events").status_code == 401
    assert client.get("/calendar.ics").status_code == 401


# --- who can create / edit / delete ----------------------------------------------------------


def test_normal_user_cannot_write_events(client, member, db):
    event = add_event(db)
    h = headers(member)
    assert client.post("/events", json=BOLO, headers=h).status_code == 403
    assert client.patch(f"/events/{event.id}", json={"title": "x"}, headers=h).status_code == 403
    assert client.delete(f"/events/{event.id}", headers=h).status_code == 403
    other = add_profile(db, "Pere")
    assert client.put(f"/events/{event.id}/attendees/{other.id}", headers=h).status_code == 403
    assert client.delete(f"/events/{event.id}/attendees/{other.id}", headers=h).status_code == 403


def test_admin_creates_bolo_with_responsibles_and_schedule(client, admin, db):
    lead = add_profile(db, "Anna")
    body = {
        **BOLO,
        "responsible_ids": [str(lead.id)],
        "schedule": [
            {"time": "20:30", "text": "Sortida"},
            {"time": "19:30", "text": "Convocatòria"},
        ],
    }
    response = client.post("/events", json=body, headers=headers(admin))
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Correfoc de Santa Eulàlia"
    assert [r["first_name"] for r in data["responsibles"]] == ["Anna"]
    assert [s["text"] for s in data["schedule"]] == ["Convocatòria", "Sortida"]
    assert data["attendee_count"] == 0 and data["is_past"] is False


def test_meeting_drops_bolo_only_fields(client, admin):
    body = {
        "kind": "meeting",
        "title": "Reunió de junta",
        "event_date": "2026-12-17",
        "meeting_point": "ignored",
        "agenda": "Balanç\n\nPressupost",
        "schedule": [{"time": "20:00", "text": "ignored"}],
    }
    data = client.post("/events", json=body, headers=headers(admin)).json()
    assert data["meeting_point"] is None
    assert data["schedule"] == []
    assert data["agenda"] == ["Balanç", "Pressupost"]


def test_responsibles_must_be_active_titulars(client, admin, db):
    supporter = add_profile(db, "Sup", member_type="supporter")
    gone = add_profile(db, "Baixa", is_active=False)
    for person in (supporter, gone, uuid.uuid4()):
        pid = getattr(person, "id", person)
        body = {**BOLO, "responsible_ids": [str(pid)]}
        assert client.post("/events", json=body, headers=headers(admin)).status_code == 422


def test_admin_edits_and_cancels(client, admin, db):
    event = add_event(db, "Vell")
    h = headers(admin)
    response = client.patch(
        f"/events/{event.id}",
        json={"title": "Nou", "status": "cancelled", "start_time": "18:00"},
        headers=h,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Nou" and data["status"] == "cancelled"
    assert data["start_time"] == "18:00:00"


def test_admin_deletes_event_and_its_signups(client, admin, member, db):
    event = add_event(db)
    db.add(EventAttendee(event_id=event.id, user_id=member.id))
    db.commit()
    assert client.delete(f"/events/{event.id}", headers=headers(admin)).status_code == 204
    assert client.get(f"/events/{event.id}", headers=headers(admin)).status_code == 404
    assert db.query(EventAttendee).count() == 0


# --- listing ---------------------------------------------------------------------------------


def test_list_filters_by_when_kind_and_range(client, member, db):
    add_event(db, "Passat", event_date=date(2026, 12, 12))
    add_event(db, "Proper", event_date=date(2027, 1, 17))
    add_event(db, "Reunió", kind="meeting", event_date=date(2026, 12, 17))
    h = headers(member)

    def titles(query: str) -> list[str]:
        return [e["title"] for e in client.get(f"/events?{query}", headers=h).json()]

    assert titles("when=upcoming") == ["Reunió", "Proper"]
    assert titles("when=past") == ["Passat"]
    assert titles("when=upcoming&kind=bolo") == ["Proper"]
    assert titles("kind=meeting") == ["Reunió"]
    assert titles("date_from=2027-01-01&date_to=2027-01-31") == ["Proper"]


def test_list_counts_and_marks_my_signup(client, member, db):
    event = add_event(db)
    other = add_profile(db, "Pere")
    db.add_all(
        [
            EventAttendee(event_id=event.id, user_id=member.id),
            EventAttendee(event_id=event.id, user_id=other.id),
        ]
    )
    db.commit()
    row = client.get("/events", headers=headers(member)).json()[0]
    assert row["attendee_count"] == 2 and row["me_attending"] is True


def test_detail_lists_attendees_without_contact_data(client, member, db):
    event = add_event(db)
    other = add_profile(db, "Pere", member_type="supporter")
    db.add(EventAttendee(event_id=event.id, user_id=other.id))
    db.commit()
    data = client.get(f"/events/{event.id}", headers=headers(member)).json()
    (person,) = data["attendees"]
    assert person["member_type"] == "supporter"
    assert not {"email", "phone", "role", "is_active"} & person.keys()


# --- attendance ------------------------------------------------------------------------------


def test_member_joins_and_leaves(client, member, db):
    event = add_event(db)
    h = headers(member)
    first = client.put(f"/events/{event.id}/attendance", headers=h).json()
    assert first["me_attending"] is True and first["attendee_count"] == 1
    again = client.put(f"/events/{event.id}/attendance", headers=h).json()
    assert again["attendee_count"] == 1  # idempotent
    left = client.delete(f"/events/{event.id}/attendance", headers=h).json()
    assert left["me_attending"] is False and left["attendee_count"] == 0


def test_there_is_no_capacity_limit(client, db):
    event = add_event(db)
    for i in range(40):
        person = add_profile(db, f"P{i}")
        response = client.put(f"/events/{event.id}/attendance", headers=headers(person))
        assert response.status_code == 200
    assert response.json()["attendee_count"] == 40


def test_cannot_change_signup_for_past_or_cancelled_events(client, member, db):
    past = add_event(db, "Passat", event_date=date(2026, 12, 12))
    cancelled = add_event(db, "Cancel·lat", status="cancelled")
    h = headers(member)
    for event in (past, cancelled):
        assert client.put(f"/events/{event.id}/attendance", headers=h).status_code == 409
        assert client.delete(f"/events/{event.id}/attendance", headers=h).status_code == 409


def test_admin_corrects_the_list_even_after_the_event(client, admin, member, db):
    past = add_event(db, "Passat", event_date=date(2026, 12, 12))
    h = headers(admin)
    added = client.put(f"/events/{past.id}/attendees/{member.id}", headers=h).json()
    assert [a["id"] for a in added["attendees"]] == [str(member.id)]
    removed = client.delete(f"/events/{past.id}/attendees/{member.id}", headers=h).json()
    assert removed["attendees"] == []


def test_admin_cannot_add_inactive_members(client, admin, db):
    event = add_event(db)
    gone = add_profile(db, "Baixa", is_active=False)
    response = client.put(f"/events/{event.id}/attendees/{gone.id}", headers=headers(admin))
    assert response.status_code == 404


# --- .ics ------------------------------------------------------------------------------------


def _unfold(text: str) -> str:
    return text.replace("\r\n ", "")


def test_event_ics_converts_madrid_time_to_utc(client, member, db):
    winter = add_event(db, "Hivern", event_date=date(2027, 2, 13), start_time=time(19, 30),
                       end_time=time(22, 0), location="Barri Gòtic, Barcelona")
    summer = add_event(db, "Estiu", event_date=date(2027, 6, 23), start_time=time(19, 30))
    h = headers(member)
    response = client.get(f"/events/{winter.id}/ics", headers=h)
    assert response.headers["content-type"].startswith("text/calendar")
    body = _unfold(response.text)
    assert "DTSTART:20270213T183000Z" in body  # CET = UTC+1
    assert "DTEND:20270213T210000Z" in body
    assert "LOCATION:Barri Gòtic\\, Barcelona" in body  # comma escaped
    assert "DTSTART:20270623T173000Z" in _unfold(
        client.get(f"/events/{summer.id}/ics", headers=h).text
    )  # CEST = UTC+2


def test_ics_all_day_when_no_time_and_cancelled_flag(client, member, db):
    event = add_event(db, "Tot el dia", event_date=date(2027, 3, 1), status="cancelled")
    body = client.get(f"/events/{event.id}/ics", headers=headers(member)).text
    assert "DTSTART;VALUE=DATE:20270301" in body
    assert "DTEND;VALUE=DATE:20270302" in body
    assert "STATUS:CANCELLED" in body


def test_calendar_ics_only_includes_the_requested_range(client, member, db):
    add_event(db, "Gener", event_date=date(2027, 1, 17))
    add_event(db, "Febrer", event_date=date(2027, 2, 13))
    body = client.get(
        "/calendar.ics?date_from=2027-02-01&date_to=2027-02-28", headers=headers(member)
    ).text
    assert "SUMMARY:Febrer" in body and "SUMMARY:Gener" not in body
    assert body.startswith("BEGIN:VCALENDAR") and body.rstrip().endswith("END:VCALENDAR")


def test_signup_options_are_stored_and_listed(client, member, db):
    event = add_event(db)
    h = headers(member)
    plain = client.put(f"/events/{event.id}/attendance", headers=h).json()
    assert plain["me_brings_car"] is False and plain["me_wants_spoken_dance"] is False

    chosen = client.put(
        f"/events/{event.id}/attendance",
        headers=h,
        json={"brings_car": True, "wants_spoken_dance": True},
    ).json()
    assert chosen["me_brings_car"] is True and chosen["me_wants_spoken_dance"] is True
    (person,) = chosen["attendees"]
    assert person["brings_car"] is True and person["wants_spoken_dance"] is True

    # A bare PUT keeps the earlier choices; an explicit body overrides them
    kept = client.put(f"/events/{event.id}/attendance", headers=h).json()
    assert kept["me_brings_car"] is True
    changed = client.put(
        f"/events/{event.id}/attendance", headers=h, json={"brings_car": False}
    ).json()
    assert changed["me_brings_car"] is False and changed["me_wants_spoken_dance"] is False

    row = client.get("/events", headers=h).json()[0]
    assert row["me_brings_car"] is False
