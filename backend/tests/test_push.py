import json
from types import SimpleNamespace

import pytest
from pywebpush import WebPushException

from app.core.settings import get_settings
from app.models import PushSubscription
from app.services import push as push_module
from app.services.push import PushMessage, WebPushSender, is_allowed_endpoint
from tests.helpers import add_event, add_profile, headers

ENDPOINT = "https://fcm.googleapis.com/fcm/send/abc"
BODY = {"endpoint": ENDPOINT, "keys": {"p256dh": "key", "auth": "secret"}}


@pytest.fixture
def configured(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "vapid_public_key", "PUBLIC")
    monkeypatch.setattr(settings, "vapid_private_key", "PRIVATE")


def subscribe(client, who, body=BODY):
    return client.put("/push/subscription", json=body, headers=headers(who))


# --- the API ---------------------------------------------------------------------------------


def test_push_endpoints_require_login(client):
    assert client.get("/push/config").status_code == 401
    assert client.put("/push/subscription", json=BODY).status_code == 401


def test_config_gives_the_public_key_and_is_empty_when_not_configured(client, member, configured):
    assert client.get("/push/config", headers=headers(member)).json() == {"public_key": "PUBLIC"}


def test_config_is_empty_without_keys(client, member, monkeypatch):
    monkeypatch.setattr(get_settings(), "vapid_public_key", "")
    assert client.get("/push/config", headers=headers(member)).json() == {"public_key": ""}
    assert subscribe(client, member).status_code == 503


def test_subscribing_is_idempotent_and_follows_the_last_member_on_the_device(
    client, db, member, configured
):
    other = add_profile(db, "Pere")
    assert subscribe(client, member).status_code == 204
    assert subscribe(client, member).status_code == 204
    assert db.query(PushSubscription).count() == 1
    assert subscribe(client, other).status_code == 204
    assert db.query(PushSubscription).one().user_id == other.id


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://fcm.googleapis.com/x",  # not https
        "https://evil.example.org/x",  # not a push service
        "https://fcm.googleapis.com.evil.org/x",
        "https://169.254.169.254/latest",
    ],
)
def test_only_real_push_services_are_accepted(client, member, configured, endpoint):
    assert subscribe(client, member, {**BODY, "endpoint": endpoint}).status_code == 422


def test_known_push_services_are_allowed():
    for url in (
        "https://fcm.googleapis.com/fcm/send/x",
        "https://updates.push.services.mozilla.com/wpush/v2/x",
        "https://web.push.apple.com/x",
        "https://wns2.notify.windows.com/x",
    ):
        assert is_allowed_endpoint(url), url


def test_unsubscribing_only_removes_my_own_device(client, db, member, configured):
    other = add_profile(db, "Pere")
    subscribe(client, member)
    unsubscribe = lambda who: client.request(  # noqa: E731
        "DELETE", "/push/subscription", json={"endpoint": ENDPOINT}, headers=headers(who)
    )
    assert unsubscribe(other).status_code == 204
    assert db.query(PushSubscription).count() == 1
    assert unsubscribe(member).status_code == 204
    assert db.query(PushSubscription).count() == 0


# --- who is notified -------------------------------------------------------------------------

EVENT = {"kind": "bolo", "title": "Correfoc", "event_date": "2027-02-13", "start_time": "19:30"}


def test_a_new_bolo_notifies_whoever_wants_bolos(client, db, admin, member, pushbox):
    quiet = add_profile(db, "Quiet", push_bolos=False)
    response = client.post("/events", json=EVENT, headers=headers(admin))
    assert response.status_code == 201
    users = pushbox.users()
    assert str(member.id) in users and str(admin.id) in users and str(quiet.id) not in users
    message = pushbox.sent[0]
    assert message.title == "Nou bolo: Correfoc"
    assert message.url == f"/bolos/{response.json()['id']}"


def test_email_and_push_preferences_are_independent(client, db, admin, pushbox, mailbox):
    only_push = add_profile(db, "OnlyPush", notify_bolos=False)
    only_email = add_profile(db, "OnlyEmail", push_bolos=False)
    client.post("/events", json=EVENT, headers=headers(admin))
    assert str(only_push.id) in pushbox.users() and str(only_email.id) not in pushbox.users()
    assert only_email.email in mailbox.to() and only_push.email not in mailbox.to()


def test_notify_false_sends_no_push(client, admin, member, pushbox):
    client.post("/events", json={**EVENT, "notify": False}, headers=headers(admin))
    assert pushbox.sent == []


def test_a_new_meeting_uses_the_meetings_preference(client, db, admin, pushbox):
    no_meetings = add_profile(db, "NoMeet", push_meetings=False)
    client.post("/events", json={**EVENT, "kind": "meeting"}, headers=headers(admin))
    assert str(no_meetings.id) not in pushbox.users()
    assert pushbox.sent[0].title.startswith("Nova reunió")


def test_changing_or_cancelling_a_bolo_notifies_only_those_signed_up(
    client, db, admin, member, pushbox
):
    from app.models import EventAttendee

    event = add_event(db, "Bolo")
    db.add(EventAttendee(event_id=event.id, user_id=member.id))
    db.commit()
    client.patch(f"/events/{event.id}", json={"location": "Plaça"}, headers=headers(admin))
    assert pushbox.users() == [str(member.id)]
    assert pushbox.sent[0].title == "Canvi al bolo: Bolo"
    pushbox.sent.clear()
    client.patch(f"/events/{event.id}", json={"status": "cancelled"}, headers=headers(admin))
    assert pushbox.sent[0].title == "Bolo cancel·lat: Bolo"
    pushbox.sent.clear()
    client.patch(f"/events/{event.id}", json={"description": "x"}, headers=headers(admin))
    assert pushbox.sent == []  # not a notable change


# --- the real sender -------------------------------------------------------------------------


@pytest.fixture
def sender(db, configured, monkeypatch):
    monkeypatch.setattr(push_module, "get_session_factory", lambda: lambda: _Ctx(db))
    return WebPushSender()


class _Ctx:
    def __init__(self, db):
        self.db = db

    def __enter__(self):
        return self.db

    def __exit__(self, *exc):
        return False


def add_sub(db, user, endpoint=ENDPOINT):
    db.add(PushSubscription(user_id=user.id, endpoint=endpoint, p256dh="k", auth="a"))
    db.commit()


def test_sender_pushes_to_every_device_of_the_member(db, member, sender, monkeypatch):
    calls = []
    monkeypatch.setattr(push_module, "webpush", lambda info, **kw: calls.append((info, kw)))
    add_sub(db, member, ENDPOINT)
    add_sub(db, member, ENDPOINT + "2")
    add_sub(db, add_profile(db, "Pere"), ENDPOINT + "3")  # someone else: not notified
    sender.send([PushMessage(member.id, "Títol", "Text", "/bolos/1")])
    assert sorted(c[0]["endpoint"] for c in calls) == [ENDPOINT, ENDPOINT + "2"]
    payload = json.loads(calls[0][1]["data"])
    assert payload == {"title": "Títol", "body": "Text", "url": "/bolos/1"}
    assert calls[0][1]["vapid_claims"]["sub"].startswith("mailto:")


def test_sender_forgets_devices_that_are_gone_but_keeps_the_others(db, member, sender, monkeypatch):
    def fake(info, **kw):
        if info["endpoint"].endswith("2"):
            raise WebPushException("gone", response=SimpleNamespace(status_code=410))
        if info["endpoint"].endswith("3"):
            raise WebPushException("flaky", response=SimpleNamespace(status_code=500))

    monkeypatch.setattr(push_module, "webpush", fake)
    for suffix in ("1", "2", "3"):
        add_sub(db, member, ENDPOINT + suffix)
    sender.send([PushMessage(member.id, "T", "B", "/")])
    left = sorted(s.endpoint for s in db.query(PushSubscription))
    assert left == [ENDPOINT + "1", ENDPOINT + "3"]  # only the 410 is deleted


def test_sender_never_raises(db, member, sender, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("network down")

    monkeypatch.setattr(push_module, "webpush", boom)
    add_sub(db, member)
    sender.send([PushMessage(member.id, "T", "B", "/")])
    assert db.query(PushSubscription).count() == 1
