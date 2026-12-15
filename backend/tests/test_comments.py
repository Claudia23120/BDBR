import uuid

from app.models import EventComment
from tests.helpers import add_event, add_profile, headers


def _post(client, event, who, body="Porto els tambors"):
    return client.post(f"/events/{event.id}/comments", json={"body": body}, headers=headers(who))


def test_comments_require_login(client, db):
    event = add_event(db)
    assert client.get(f"/events/{event.id}/comments").status_code == 401
    assert client.post(f"/events/{event.id}/comments", json={"body": "hola"}).status_code == 401


def test_member_comments_on_bolo_and_meeting_in_order(client, member, db):
    for kind in ("bolo", "meeting"):
        event = add_event(db, kind=kind)
        first = _post(client, event, member, "Primer")
        assert first.status_code == 201
        assert first.json()["first_name"] == "Maria"
        assert first.json()["can_delete"] is True
        _post(client, event, member, "Segon")
        bodies = [
            c["body"]
            for c in client.get(f"/events/{event.id}/comments", headers=headers(member)).json()
        ]
        assert bodies == ["Primer", "Segon"]


def test_comment_is_trimmed_and_cannot_be_empty(client, member, db):
    event = add_event(db)
    assert _post(client, event, member, "  hola  ").json()["body"] == "hola"
    assert _post(client, event, member, "   ").status_code == 422
    assert _post(client, event, member, "x" * 2001).status_code == 422


def test_unknown_event_is_404(client, member):
    missing = uuid.uuid4()
    assert client.get(f"/events/{missing}/comments", headers=headers(member)).status_code == 404
    response = client.post(
        f"/events/{missing}/comments", json={"body": "x"}, headers=headers(member)
    )
    assert response.status_code == 404


def test_only_author_or_admin_can_delete(client, member, admin, db):
    event = add_event(db)
    other = add_profile(db, "Pere")
    comment = _post(client, event, member).json()
    url = f"/events/{event.id}/comments/{comment['id']}"

    seen_by_other = client.get(f"/events/{event.id}/comments", headers=headers(other)).json()
    assert seen_by_other[0]["can_delete"] is False
    assert client.delete(url, headers=headers(other)).status_code == 403

    seen_by_admin = client.get(f"/events/{event.id}/comments", headers=headers(admin)).json()
    assert seen_by_admin[0]["can_delete"] is True
    assert client.delete(url, headers=headers(admin)).status_code == 204

    again = _post(client, event, member).json()
    own = f"/events/{event.id}/comments/{again['id']}"
    assert client.delete(own, headers=headers(member)).status_code == 204
    assert client.get(f"/events/{event.id}/comments", headers=headers(member)).json() == []


def test_comment_of_another_event_is_not_reachable(client, member, db):
    one, two = add_event(db, "Un"), add_event(db, "Dos")
    comment = _post(client, one, member).json()
    url = f"/events/{two.id}/comments/{comment['id']}"
    assert client.delete(url, headers=headers(member)).status_code == 404


def test_deleting_the_event_removes_its_comments(client, member, admin, db):
    event = add_event(db)
    _post(client, event, member)
    assert client.delete(f"/events/{event.id}", headers=headers(admin)).status_code == 204
    assert db.query(EventComment).count() == 0
