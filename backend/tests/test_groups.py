import uuid

import pytest

from app.services.groups import MAX_DIRECTORS, is_director, slugify
from tests.helpers import add_group, add_profile, headers, join


@pytest.fixture
def music(db):
    return add_group(db, "Música", has_directors=True)


def url(group, suffix=""):
    return f"/groups/{group.id}{suffix}"


# --- who can manage ----------------------------------------------------------------------------


def test_groups_require_login(client):
    assert client.get("/groups").status_code == 401


def test_normal_user_cannot_manage_groups(client, member, music, db):
    h = headers(member)
    other = add_profile(db, "Pere")
    assert client.post("/groups", json={"name": "X"}, headers=h).status_code == 403
    assert client.get(url(music), headers=h).status_code == 403
    assert client.patch(url(music), json={"name": "X"}, headers=h).status_code == 403
    assert client.put(url(music, f"/members/{other.id}"), headers=h).status_code == 403
    assert client.delete(url(music, f"/members/{other.id}"), headers=h).status_code == 403
    promote = client.patch(
        url(music, f"/members/{member.id}"), json={"is_director": True}, headers=h
    )
    assert promote.status_code == 403


def test_members_only_list_open_groups_and_their_own(client, member, db):
    add_group(db, "Música", visibility="open")
    add_group(db, "Material", visibility="private")
    mine = add_group(db, "Comunicació", visibility="private")
    join(db, mine, member)
    names = {g["name"] for g in client.get("/groups", headers=headers(member)).json()}
    assert names == {"Música", "Comunicació"}  # the private group they don't belong to is hidden


def test_the_junta_sees_every_group(client, admin, db):
    add_group(db, "Música", visibility="open")
    add_group(db, "Material", visibility="private")
    names = {g["name"] for g in client.get("/groups", headers=headers(admin)).json()}
    assert names == {"Música", "Material"}


# --- groups ------------------------------------------------------------------------------------


def test_admin_creates_a_group(client, admin):
    body = {"name": "Comunicació i Xarxes", "visibility": "open"}
    response = client.post("/groups", json=body, headers=headers(admin))
    assert response.status_code == 201
    data = response.json()
    assert data["slug"] == "comunicacio-i-xarxes" and data["has_directors"] is False
    assert data["visibility"] == "open" and data["members"] == []


def test_new_groups_are_private_unless_said_otherwise(client, admin):
    data = client.post("/groups", json={"name": "Secret"}, headers=headers(admin)).json()
    assert data["visibility"] == "private"


def test_group_names_are_unique_and_slugs_never_clash(client, admin, db):
    add_group(db, "Música", has_directors=True)
    h = headers(admin)
    assert client.post("/groups", json={"name": "música"}, headers=h).status_code == 409
    first = client.post("/groups", json={"name": "Colla"}, headers=h).json()
    second = client.post("/groups", json={"name": "Colla!"}, headers=h).json()
    assert first["slug"] == "colla" and second["slug"] == "colla-2"


def test_slugify_handles_accents_and_symbols():
    assert slugify("Música") == "musica"
    assert slugify("  Foc & Seguretat  ") == "foc-seguretat"
    assert slugify("!!!") == "grup"


def test_admin_changes_visibility_and_description(client, admin, music):
    h = headers(admin)
    data = client.patch(
        url(music), json={"visibility": "private", "description": "Nova"}, headers=h
    ).json()
    assert data["visibility"] == "private" and data["description"] == "Nova"


# --- members -----------------------------------------------------------------------------------


def test_add_and_remove_members(client, admin, music, db):
    anna = add_profile(db, "Anna")
    h = headers(admin)
    added = client.put(url(music, f"/members/{anna.id}"), headers=h).json()
    assert [m["first_name"] for m in added["members"]] == ["Anna"] and added["member_count"] == 1
    again = client.put(url(music, f"/members/{anna.id}"), headers=h).json()
    assert again["member_count"] == 1  # idempotent
    removed = client.delete(url(music, f"/members/{anna.id}"), headers=h).json()
    assert removed["members"] == []


def test_cannot_add_inactive_or_unknown_people(client, admin, music, db):
    gone = add_profile(db, "Baixa", is_active=False)
    h = headers(admin)
    assert client.put(url(music, f"/members/{gone.id}"), headers=h).status_code == 404
    assert client.put(url(music, f"/members/{uuid.uuid4()}"), headers=h).status_code == 404


def test_deactivated_members_disappear_from_the_group(client, admin, music, db):
    leaver = add_profile(db, "Se'n va")
    join(db, music, leaver, director=True)
    leaver.is_active = False
    db.commit()
    data = client.get(url(music), headers=headers(admin)).json()
    assert data["members"] == [] and data["director_count"] == 0


def test_the_member_list_has_no_contact_data(client, admin, music, db):
    join(db, music, add_profile(db, "Anna", dni="12345678Z"))
    (person,) = client.get(url(music), headers=headers(admin)).json()["members"]
    assert set(person) == {"id", "first_name", "last_name", "member_type", "is_director"}


# --- directors ---------------------------------------------------------------------------------


def make_director(client, admin, group, person):
    return client.patch(
        url(group, f"/members/{person.id}"), json={"is_director": True}, headers=headers(admin)
    )


def test_a_member_can_be_made_director_and_back(client, admin, music, db):
    anna = add_profile(db, "Anna")
    join(db, music, anna)
    assert make_director(client, admin, music, anna).json()["director_count"] == 1
    assert is_director(db, anna) is True
    off = client.patch(
        url(music, f"/members/{anna.id}"), json={"is_director": False}, headers=headers(admin)
    )
    assert off.json()["director_count"] == 0 and is_director(db, anna) is False


def test_at_most_four_directors(client, admin, music, db):
    people = [add_profile(db, f"P{i}") for i in range(MAX_DIRECTORS + 1)]
    for person in people:
        join(db, music, person)
    for person in people[:MAX_DIRECTORS]:
        assert make_director(client, admin, music, person).status_code == 200
    fifth = make_director(client, admin, music, people[MAX_DIRECTORS])
    assert fifth.status_code == 409
    assert client.get(url(music), headers=headers(admin)).json()["director_count"] == MAX_DIRECTORS
    # Freeing a slot lets the next one in
    client.patch(
        url(music, f"/members/{people[0].id}"), json={"is_director": False}, headers=headers(admin)
    )
    assert make_director(client, admin, music, people[MAX_DIRECTORS]).status_code == 200


def test_setting_an_existing_director_again_does_not_hit_the_limit(client, admin, music, db):
    people = [add_profile(db, f"P{i}") for i in range(MAX_DIRECTORS)]
    for person in people:
        join(db, music, person, director=True)
    assert make_director(client, admin, music, people[0]).status_code == 200


def test_a_deactivated_director_frees_their_slot(client, admin, music, db):
    people = [add_profile(db, f"P{i}") for i in range(MAX_DIRECTORS)]
    for person in people:
        join(db, music, person, director=True)
    newcomer = add_profile(db, "Nova")
    join(db, music, newcomer)
    assert make_director(client, admin, music, newcomer).status_code == 409
    people[0].is_active = False
    db.commit()
    assert make_director(client, admin, music, newcomer).status_code == 200


def test_an_admin_can_also_be_a_director(client, admin, music, db):
    join(db, music, admin)
    assert make_director(client, admin, music, admin).status_code == 200
    assert is_director(db, admin) is True


def test_only_members_can_be_directors(client, admin, music, db):
    outsider = add_profile(db, "Fora")
    assert make_director(client, admin, music, outsider).status_code == 404


def test_groups_without_directors_reject_the_switch(client, admin, db):
    plain = add_group(db, "Material", has_directors=False)
    anna = add_profile(db, "Anna")
    join(db, plain, anna)
    assert make_director(client, admin, plain, anna).status_code == 409
    assert is_director(db, anna, slug="material") is False


def test_leaving_the_group_removes_director_status(client, admin, music, db):
    anna = add_profile(db, "Anna")
    join(db, music, anna, director=True)
    client.delete(url(music, f"/members/{anna.id}"), headers=headers(admin))
    assert is_director(db, anna) is False
