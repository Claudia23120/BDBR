from datetime import date, time

from app.emails.dates import long_date
from app.emails.render import agenda_html, single_line
from app.models import EventAttendee
from app.services.email import NullSender
from tests.helpers import add_event, add_profile, headers

BOLO = {"kind": "bolo", "title": "Correfoc de Santa Eulàlia", "event_date": "2027-02-13",
        "start_time": "19:30", "end_time": "22:00", "location": "Barri Gòtic",
        "meeting_point": "Plaça de Sant Jaume", "description": "Gran correfoc."}
MEETING = {"kind": "meeting", "title": "Reunió de junta", "event_date": "2026-12-17",
           "start_time": "20:00", "end_time": "21:30", "location": "Local",
           "agenda": "Balanç\nPressupost"}


def create(client, admin, body):
    response = client.post("/events", json=body, headers=headers(admin))
    assert response.status_code == 201, response.text
    return response.json()


# --- new bolo / meeting ----------------------------------------------------------------------


def test_new_bolo_is_sent_one_email_per_member(client, admin, member, db, mailbox):
    add_profile(db, "Pere")
    create(client, admin, BOLO)
    assert mailbox.to() == ["admin@example.org", "maria@example.org", "pere@example.org"]
    first = mailbox.sent[0]
    assert first.subject == "Nou bolo: Correfoc de Santa Eulàlia · Dissabte, 13 de febrer de 2027"
    assert "Plaça de Sant Jaume" in first.html and "19:30 – 22:00" in first.html


def test_recipients_never_see_each_others_addresses(client, admin, member, db, mailbox):
    add_profile(db, "Pere")
    create(client, admin, BOLO)
    for message in mailbox.sent:
        others = {m.to for m in mailbox.sent} - {message.to}
        assert not any(address in message.html or address in message.subject for address in others)


def test_switch_off_sends_nothing(client, admin, member, mailbox):
    create(client, admin, {**BOLO, "notify": False})
    assert mailbox.sent == []


def test_members_who_opted_out_or_left_are_skipped(client, admin, db, mailbox):
    add_profile(db, "Callat", notify_bolos=False)
    add_profile(db, "Baixa", is_active=False)
    add_profile(db, "Activa")
    create(client, admin, BOLO)
    assert mailbox.to() == ["activa@example.org", "admin@example.org"]


def test_meetings_follow_the_meetings_preference(client, admin, db, mailbox):
    add_profile(db, "SensBolos", notify_bolos=False)  # still gets meetings
    add_profile(db, "SensReunions", notify_meetings=False)
    create(client, admin, MEETING)
    assert mailbox.to() == ["admin@example.org", "sensbolos@example.org"]
    message = next(m for m in mailbox.sent if m.to == "sensbolos@example.org")
    assert message.subject.startswith("Nova reunió: Reunió de junta")
    assert "<li>Balanç</li>" in message.html and "<li>Pressupost</li>" in message.html
    assert "20:00" in message.html and "21:30" in message.html


def test_user_text_is_escaped_in_the_email(client, admin, mailbox):
    body = {**BOLO, "title": "<script>alert(1)</script>", "description": "<img src=x onerror=y>"}
    create(client, admin, body)
    html = mailbox.sent[0].html
    assert "<script>alert(1)</script>" not in html and "<img src=x" not in html
    assert "&lt;script&gt;" in html


def test_agenda_lines_are_escaped():
    html = str(agenda_html("<b>x</b>\n\n  y  "))
    assert "<li>&lt;b&gt;x&lt;/b&gt;</li>" in html and "<li>y</li>" in html
    assert str(agenda_html(None)) == ""


def test_subjects_cannot_carry_line_breaks(client, admin, mailbox):
    create(client, admin, {**BOLO, "title": "Bolo\r\nBcc: ladron@example.org"})
    assert "\n" not in mailbox.sent[0].subject and "\r" not in mailbox.sent[0].subject
    assert single_line("a\nb\r\nc") == "a b c"


def test_each_email_links_to_the_event_and_to_the_profile(client, admin, mailbox):
    data = create(client, admin, BOLO)
    html = mailbox.sent[0].html
    assert f"/bolos/{data['id']}" in html and "/perfil" in html


def test_creating_works_when_email_is_not_configured(client, admin):
    from app.main import app
    from app.services.email import get_email_sender

    app.dependency_overrides[get_email_sender] = lambda: NullSender()
    assert client.post("/events", json=BOLO, headers=headers(admin)).status_code == 201


# --- changes and cancellations ---------------------------------------------------------------


def make_signed_up_bolo(db, *people):
    event = add_event(db, "Sant Antoni", event_date=date(2027, 1, 17), start_time=time(11, 0))
    for person in people:
        db.add(EventAttendee(event_id=event.id, user_id=person.id))
    db.commit()
    return event


def test_change_goes_only_to_people_signed_up(client, admin, member, db, mailbox):
    event = make_signed_up_bolo(db, member)
    add_profile(db, "NoApuntat")
    client.patch(f"/events/{event.id}", json={"start_time": "12:00"}, headers=headers(admin))
    assert mailbox.to() == ["maria@example.org"]
    message = mailbox.sent[0]
    assert message.subject == "Canvi al bolo: Sant Antoni" and "12:00" in message.html
    assert "cancel·lat" not in message.html


def test_cancelling_says_so(client, admin, member, db, mailbox):
    event = make_signed_up_bolo(db, member)
    client.patch(f"/events/{event.id}", json={"status": "cancelled"}, headers=headers(admin))
    assert "Aquest bolo ha estat cancel·lat." in mailbox.sent[0].html


def test_minor_edits_send_nothing(client, admin, member, db, mailbox):
    event = make_signed_up_bolo(db, member)
    client.patch(
        f"/events/{event.id}",
        json={"description": "Nova descripció", "schedule": [{"time": "11:00", "text": "Sortida"}]},
        headers=headers(admin),
    )
    assert mailbox.sent == []


def test_saving_without_real_changes_sends_nothing(client, admin, member, db, mailbox):
    event = make_signed_up_bolo(db, member)
    client.patch(f"/events/{event.id}", json={"title": "Sant Antoni"}, headers=headers(admin))
    assert mailbox.sent == []


def test_change_emails_respect_the_bolo_preference(client, admin, db, mailbox):
    quiet = add_profile(db, "Callat", notify_bolos=False)
    event = make_signed_up_bolo(db, quiet)
    client.patch(f"/events/{event.id}", json={"event_date": "2027-01-18"}, headers=headers(admin))
    assert mailbox.sent == []


def test_meeting_changes_do_not_email(client, admin, member, db, mailbox):
    event = add_event(db, "Reunió", kind="meeting", event_date=date(2027, 1, 17))
    db.add(EventAttendee(event_id=event.id, user_id=member.id))
    db.commit()
    client.patch(f"/events/{event.id}", json={"status": "cancelled"}, headers=headers(admin))
    assert mailbox.sent == []


def test_catalan_long_dates():
    assert long_date(date(2027, 2, 13)) == "Dissabte, 13 de febrer de 2027"
    assert long_date(date(2027, 4, 10)) == "Dissabte, 10 d'abril de 2027"


def test_logo_url_comes_from_the_frontend_address(monkeypatch):
    from app.core.settings import get_settings

    monkeypatch.setenv("FRONTEND_URL", "https://intranet.example.org/")
    get_settings.cache_clear()
    assert get_settings().email_logo_url == "https://intranet.example.org/img/logo-ocre.png"
    get_settings.cache_clear()
