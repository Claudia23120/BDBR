import uuid

from tests.helpers import add_profile, headers

PRIVATE_FIELDS = {
    "email",
    "phone",
    "dni",
    "birth_date",
    "emergency_contact_name",
    "emergency_contact_phone",
    "role",
    "is_active",
}


def test_normal_user_cannot_use_admin_endpoints(client, member):
    h = headers(member)
    assert client.get("/users", headers=h).status_code == 403
    body = {"email": "x@example.org", "first_name": "X", "last_name": "Y"}
    assert client.post("/users", json=body, headers=h).status_code == 403
    assert client.patch(f"/users/{member.id}", json={"role": "admin"}, headers=h).status_code == 403


def test_members_list_never_exposes_contact_data(client, member, db):
    add_profile(db, "Pere", emergency_contact_name="[Cognom]")
    response = client.get("/members", headers=headers(member))
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 2
    for row in rows:
        assert not PRIVATE_FIELDS & row.keys()


def test_members_list_excludes_inactive_and_filters(client, member, db):
    add_profile(db, "Baixa", is_active=False)
    add_profile(db, "Suport", member_type="supporter")
    h = headers(member)
    names = {m["first_name"] for m in client.get("/members", headers=h).json()}
    assert names == {"Maria", "Suport"}
    only_supporters = client.get("/members?member_type=supporter", headers=h).json()
    assert [m["first_name"] for m in only_supporters] == ["Suport"]
    assert [m["first_name"] for m in client.get("/members?q=mar", headers=h).json()] == ["Maria"]


def test_member_cannot_change_own_role_or_type(client, member):
    h = headers(member)
    for field, value in (("role", "admin"), ("member_type", "supporter"), ("is_active", False)):
        assert client.patch("/me", json={field: value}, headers=h).status_code == 422


def test_member_can_edit_own_profile(client, member):
    response = client.patch(
        "/me", json={"phone": "[Telèfon]2", "notify_bolos": False}, headers=headers(member)
    )
    assert response.status_code == 200
    assert response.json()["notify_bolos"] is False


def test_admin_lists_users_with_inactive(client, admin, db):
    add_profile(db, "Baixa", is_active=False)
    rows = client.get("/users", headers=headers(admin)).json()
    assert {r["first_name"] for r in rows} == {"Admin", "Baixa"}
    assert all("phone" in r for r in rows)


def test_admin_invites_user(client, admin, fake_auth):
    body = {"email": "Nou@Example.org", "first_name": "Nou", "last_name": "[Cognom]"}
    response = client.post("/users", json=body, headers=headers(admin))
    assert response.status_code == 201
    assert fake_auth.invited == ["nou@example.org"]
    assert response.json()["role"] == "normal"
    duplicate = client.post("/users", json=body, headers=headers(admin))
    assert duplicate.status_code == 409


def test_deactivation_blocks_access_and_keeps_user(client, admin, member, fake_auth):
    response = client.patch(
        f"/users/{member.id}", json={"is_active": False}, headers=headers(admin)
    )
    assert response.status_code == 200
    assert fake_auth.banned[member.id] is True
    assert client.get("/me", headers=headers(member)).status_code == 403

    again = client.patch(f"/users/{member.id}", json={"is_active": True}, headers=headers(admin))
    assert again.json()["is_active"] is True
    assert fake_auth.banned[member.id] is False
    assert client.get("/me", headers=headers(member)).status_code == 200


def test_admin_cannot_lock_self_out(client, admin):
    h = headers(admin)
    url = f"/users/{admin.id}"
    assert client.patch(url, json={"is_active": False}, headers=h).status_code == 400
    assert client.patch(url, json={"role": "normal"}, headers=h).status_code == 400


def test_unknown_user_is_404(client, admin):
    url = f"/users/{uuid.uuid4()}"
    response = client.patch(url, json={"role": "admin"}, headers=headers(admin))
    assert response.status_code == 404


def test_push_preferences_are_edited_apart_from_the_email_ones(client, member):
    h = headers(member)
    body = client.patch("/me", json={"push_bolos": False}, headers=h).json()
    assert body["push_bolos"] is False and body["notify_bolos"] is True
    ignored = client.patch("/me", json={"push_rehearsals": None}, headers=h).json()
    assert ignored["push_rehearsals"] is True
