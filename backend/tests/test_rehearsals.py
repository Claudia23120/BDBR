from datetime import UTC, date

import pytest

from app.models import MusicMemberFlag, RehearsalSignup
from tests.helpers import (
    add_group,
    add_profile,
    add_rehearsal,
    headers,
    join,
    make_regular,
    sign,
)

FUTURE = date(2027, 1, 13)
TODAY = date(2026, 12, 14)  # frozen by the autouse fixture
PAST = date(2026, 12, 9)
FORBIDDEN_KEYS = {"priority", "has_priority", "good_level", "goodlevel"}


@pytest.fixture
def music_group(db):
    return add_group(db, "Música", has_directors=True)


@pytest.fixture
def director(db, music_group):
    person = add_profile(db, "Direct")
    join(db, music_group, person, director=True)
    return person


@pytest.fixture
def day(db):
    return add_rehearsal(db, FUTURE)


def titulars(db, n, prefix="T"):
    return [add_profile(db, f"{prefix}{i}") for i in range(n)]


def sign_up(client, rehearsal, person):
    return client.put(f"/rehearsals/{rehearsal.id}/signup", headers=headers(person))


def keys_of(value) -> set[str]:
    """Every dictionary key in a JSON document, however deep."""
    if isinstance(value, dict):
        return set(value) | {k for v in value.values() for k in keys_of(v)}
    if isinstance(value, list):
        return {k for v in value for k in keys_of(v)}
    return set()


def mine(client, rehearsal, person):
    rows = client.get("/rehearsals?when=all", headers=headers(person)).json()
    return next(r for r in rows if r["id"] == str(rehearsal.id))


# --- the seat rules --------------------------------------------------------------------------


def test_everyone_starts_with_priority_so_six_titulars_fit_and_the_seventh_does_not(
    client, db, day
):
    people = titulars(db, 7)
    for person in people[:6]:
        assert sign_up(client, day, person).status_code == 200
    seventh = sign_up(client, day, people[6])
    assert seventh.status_code == 409 and seventh.json()["detail"] == "rehearsal_full"


def test_members_without_priority_only_get_the_three_general_seats(client, db, day):
    regulars = titulars(db, 4, "R")
    for person in regulars:
        make_regular(db, person)
    for person in regulars[:3]:
        assert sign_up(client, day, person).status_code == 200
    fourth = sign_up(client, day, regulars[3])
    assert fourth.status_code == 409 and fourth.json()["detail"] == "rehearsal_priority_only"
    # ...but someone with priority can still use the reserved seats
    newcomer = add_profile(db, "Nova")
    assert sign_up(client, day, newcomer).status_code == 200


def test_the_six_titular_seats_are_three_general_plus_three_reserved(client, db, day):
    regulars = titulars(db, 3, "R")
    for person in regulars:
        make_regular(db, person)
        sign_up(client, day, person)
    priority = titulars(db, 4, "P")
    results = [sign_up(client, day, person).status_code for person in priority]
    assert results == [200, 200, 200, 409]  # 3 reserved taken, nothing left


def test_priority_members_take_the_reserved_seats_first(client, db, day):
    priority = titulars(db, 4, "P")
    for person in priority:
        sign_up(client, day, person)
    seats = mine(client, day, priority[0])["seats"]
    assert seats == {
        "reserved_filled": 3,
        "general_filled": 1,
        "supporter_filled": 0,
        "director_filled": 0,
    }


def test_a_full_day_blocks_a_member_without_priority_with_a_plain_full_state(client, db, day):
    for person in titulars(db, 6, "P"):
        sign_up(client, day, person)
    regular = add_profile(db, "Regular")
    make_regular(db, regular)
    assert mine(client, day, regular)["me"]["state"] == "full"


def test_the_single_supporter_seat_goes_to_whoever_comes_first(client, db, day):
    first = add_profile(db, "S1", member_type="supporter")
    second = add_profile(db, "S2", member_type="supporter")
    assert sign_up(client, day, first).status_code == 200
    blocked = sign_up(client, day, second)
    assert blocked.status_code == 409 and blocked.json()["detail"] == "rehearsal_full"


def test_a_director_takes_the_extra_seat_even_when_the_titular_seats_are_full(
    client, db, day, director
):
    for person in titulars(db, 6, "P"):
        sign_up(client, day, person)
    assert mine(client, day, director)["me"]["state"] == "open"
    assert sign_up(client, day, director).status_code == 200
    row = mine(client, day, director)
    assert row["seats"]["director_filled"] == 1 and row["count"] == 7
    assert row["seats"]["general_filled"] + row["seats"]["reserved_filled"] == 6


def test_the_director_seat_is_single_so_a_second_director_uses_a_normal_seat(
    client, db, day, director, music_group
):
    second = add_profile(db, "Direct2")
    join(db, music_group, second, director=True)
    for person in titulars(db, 6, "P"):
        sign_up(client, day, person)
    assert sign_up(client, day, director).status_code == 200
    blocked = sign_up(client, day, second)
    assert blocked.status_code == 409 and blocked.json()["detail"] == "rehearsal_full"


def test_a_director_seat_is_freed_for_the_next_director_when_they_leave(
    client, db, day, director, music_group
):
    second = add_profile(db, "Direct2")
    join(db, music_group, second, director=True)
    sign_up(client, day, director)
    assert sign_up(client, day, second).status_code == 200  # a normal seat
    assert mine(client, day, second)["seats"]["director_filled"] == 1
    client.delete(f"/rehearsals/{day.id}/signup", headers=headers(director))
    row = mine(client, day, second)
    assert row["seats"]["director_filled"] == 1 and row["count"] == 1


def test_supporters_and_titulars_do_not_compete_for_seats(client, db, day):
    for person in titulars(db, 6, "P"):
        sign_up(client, day, person)
    supporter = add_profile(db, "Sup", member_type="supporter")
    assert sign_up(client, day, supporter).status_code == 200
    assert mine(client, day, supporter)["count"] == 7
    other_titular = add_profile(db, "Extra")
    assert sign_up(client, day, other_titular).status_code == 409  # a titular can't use that seat


def test_my_state_describes_what_i_can_do_without_saying_why(client, db, day):
    regulars = titulars(db, 3, "R")
    for person in regulars:
        make_regular(db, person)
        sign_up(client, day, person)
    blocked = add_profile(db, "Bloq")
    make_regular(db, blocked)
    assert mine(client, day, blocked)["me"]["state"] == "priority_only"
    assert mine(client, day, regulars[0])["me"]["state"] == "going"
    newcomer = add_profile(db, "Nova")
    assert mine(client, day, newcomer)["me"]["state"] == "open"


def test_signing_up_twice_is_harmless_and_cancelling_frees_the_seat(client, db, day):
    person = add_profile(db, "Anna")
    sign_up(client, day, person)
    assert sign_up(client, day, person).json()["count"] == 1
    gone = client.delete(f"/rehearsals/{day.id}/signup", headers=headers(person)).json()
    assert gone["count"] == 0 and gone["me"]["state"] == "open"


def test_nobody_is_expelled_when_priorities_change(client, db, day):
    person = add_profile(db, "Anna")
    sign_up(client, day, person)
    make_regular(db, person)  # now they'd have no priority...
    assert mine(client, day, person)["me"]["state"] == "going"  # ...but they keep their seat


def test_a_deactivated_member_frees_their_seat(client, db, day):
    people = titulars(db, 6, "P")
    for person in people:
        sign_up(client, day, person)
    people[0].is_active = False
    db.commit()
    assert sign_up(client, day, add_profile(db, "Nova")).status_code == 200


def test_past_rehearsals_cannot_be_joined_or_left(client, db):
    past = add_rehearsal(db, PAST)
    person = add_profile(db, "Anna")
    assert sign_up(client, past, person).status_code == 409
    assert (
        client.delete(f"/rehearsals/{past.id}/signup", headers=headers(person)).status_code == 409
    )


def test_rehearsal_day_itself_is_still_open(client, db):
    today = add_rehearsal(db, TODAY)
    assert sign_up(client, today, add_profile(db, "Anna")).status_code == 200


# --- privacy ---------------------------------------------------------------------------------


def test_members_never_receive_priority_or_good_level(client, db, day, member):
    regular = add_profile(db, "Regular")
    make_regular(db, regular)
    sign_up(client, day, regular)
    sign_up(client, day, add_profile(db, "Nova"))
    for who in (member, regular):
        rows = client.get("/rehearsals?when=all", headers=headers(who)).json()
        assert not FORBIDDEN_KEYS & {k.lower() for k in keys_of(rows)}
    assert not FORBIDDEN_KEYS & {
        k.lower() for k in keys_of(client.get("/me", headers=headers(member)).json())
    }
    assert not FORBIDDEN_KEYS & {
        k.lower() for k in keys_of(client.get("/members", headers=headers(member)).json())
    }


def test_only_directors_can_use_the_private_music_endpoints(client, db, member, admin, director):
    target = add_profile(db, "Anna")
    for who in (member, admin):  # a plain admin is not a director
        h = headers(who)
        assert client.get("/music/members", headers=h).status_code == 403
        body = {"good_level": True}
        assert client.patch(f"/music/members/{target.id}", json=body, headers=h).status_code == 403
    assert client.get("/music/members", headers=headers(director)).status_code == 200


def test_the_junta_sees_attendance_counters_but_not_good_level_or_priority(
    client, db, admin, member, director
):
    rows = client.get("/music/attendance", headers=headers(admin)).json()
    assert rows and not FORBIDDEN_KEYS & {k.lower() for k in keys_of(rows)}
    assert {"rehearsals_attended", "minimum", "below_minimum"} <= set(rows[0])
    assert client.get("/music/attendance", headers=headers(member)).status_code == 403


def test_directors_see_priority_in_the_roll_call(client, db, day, director):
    regular = add_profile(db, "Regular")
    make_regular(db, regular)
    newcomer = add_profile(db, "Nova")
    past = add_rehearsal(db, PAST)
    sign(db, past, regular)
    sign(db, past, newcomer)
    people = {
        p["first_name"]: p
        for p in client.get(f"/rehearsals/{past.id}/roll-call", headers=headers(director)).json()[
            "people"
        ]
    }
    assert people["Regular"]["priority"] is False and people["Nova"]["priority"] is True


def test_the_good_level_mark_decides_priority(client, db, director):
    anna = add_profile(db, "Anna")
    make_regular(db, anna, good_level=False)  # attended enough, but no good level
    h = headers(director)
    rows = {r["first_name"]: r for r in client.get("/music/members", headers=h).json()}
    assert rows["Anna"]["has_priority"] is True and rows["Anna"]["below_minimum"] is False
    marked = client.patch(f"/music/members/{anna.id}", json={"good_level": True}, headers=h).json()
    assert marked["good_level"] is True and marked["has_priority"] is False
    assert db.get(MusicMemberFlag, anna.id).good_level is True


def test_supporters_never_have_priority(client, db, director):
    sup = add_profile(db, "Sup", member_type="supporter")
    row = next(
        r
        for r in client.get("/music/members", headers=headers(director)).json()
        if r["id"] == str(sup.id)
    )
    assert row["has_priority"] is False


# --- directors manage the days ---------------------------------------------------------------


def test_only_directors_create_edit_and_delete_rehearsals(client, db, member, admin, director, day):
    body = {"rehearsal_date": "2027-02-03", "start_time": "20:30", "location": "Local"}
    for who in (member, admin):
        h = headers(who)
        assert client.post("/rehearsals", json=body, headers=h).status_code == 403
        assert (
            client.patch(f"/rehearsals/{day.id}", json={"location": "x"}, headers=h).status_code
            == 403
        )
        assert client.delete(f"/rehearsals/{day.id}", headers=h).status_code == 403
    created = client.post("/rehearsals", json=body, headers=headers(director))
    assert created.status_code == 201 and created.json()["count"] == 0


def test_validated_days_cannot_be_edited_or_deleted(client, db, director):
    done = add_rehearsal(db, PAST)
    sign(db, add_rehearsal(db, PAST), add_profile(db, "X"))  # unrelated day
    h = headers(director)
    sign(db, done, add_profile(db, "Anna"), attended=True)
    assert client.post(f"/rehearsals/{done.id}/validate", headers=h).status_code == 200
    assert (
        client.patch(f"/rehearsals/{done.id}", json={"location": "x"}, headers=h).status_code == 409
    )
    assert client.delete(f"/rehearsals/{done.id}", headers=h).status_code == 409


def test_a_director_can_sign_people_up_and_remove_them_before_the_day(client, db, day, director):
    anna = add_profile(db, "Anna")
    h = headers(director)
    added = client.put(f"/rehearsals/{day.id}/signups/{anna.id}", headers=h).json()
    assert [a["first_name"] for a in added["attendees"]] == ["Anna"]
    assert client.delete(f"/rehearsals/{day.id}/signups/{anna.id}", headers=h).json()["count"] == 0


def test_directors_signing_people_up_still_follow_the_seat_rules(client, db, day, director):
    for person in titulars(db, 6, "P"):
        sign_up(client, day, person)
    extra = add_profile(db, "Extra")
    response = client.put(f"/rehearsals/{day.id}/signups/{extra.id}", headers=headers(director))
    assert response.status_code == 409


def test_normal_members_cannot_sign_others_up(client, db, day, member):
    other = add_profile(db, "Pere")
    assert (
        client.put(f"/rehearsals/{day.id}/signups/{other.id}", headers=headers(member)).status_code
        == 403
    )


# --- roll call and validation ----------------------------------------------------------------


def test_attendance_is_marked_only_by_directors_and_only_once_the_day_has_come(
    client, db, day, director, member
):
    sign(db, day, member)
    target = f"/rehearsals/{day.id}/signups/{member.id}/attendance"
    assert client.put(target, json={"attended": True}, headers=headers(member)).status_code == 403
    assert client.put(target, json={"attended": True}, headers=headers(director)).status_code == 409
    past = add_rehearsal(db, PAST)
    sign(db, past, member)
    ok = client.put(
        f"/rehearsals/{past.id}/signups/{member.id}/attendance",
        json={"attended": True},
        headers=headers(director),
    )
    assert ok.status_code == 200 and ok.json()["came"] == 1


def test_walk_ins_are_added_even_when_the_day_is_full(client, db, director):
    past = add_rehearsal(db, PAST)
    for person in titulars(db, 6, "P"):
        sign(db, past, person)
    late = add_profile(db, "Tard")
    response = client.post(
        f"/rehearsals/{past.id}/walk-ins", json={"user_id": str(late.id)}, headers=headers(director)
    )
    assert response.status_code == 200
    row = next(p for p in response.json()["people"] if p["first_name"] == "Tard")
    assert row["walk_in"] is True and row["attended"] is True
    assert db.get(RehearsalSignup, (past.id, late.id)).walk_in is True


def test_a_walk_in_who_was_signed_up_is_just_marked_present(client, db, director, member):
    past = add_rehearsal(db, PAST)
    sign(db, past, member)
    client.post(
        f"/rehearsals/{past.id}/walk-ins",
        json={"user_id": str(member.id)},
        headers=headers(director),
    )
    signup = db.get(RehearsalSignup, (past.id, member.id))
    assert signup.attended is True and signup.walk_in is False


def test_walk_ins_are_refused_before_the_day_and_for_inactive_members(client, db, day, director):
    h = headers(director)
    anna = add_profile(db, "Anna")
    assert (
        client.post(
            f"/rehearsals/{day.id}/walk-ins", json={"user_id": str(anna.id)}, headers=h
        ).status_code
        == 409
    )
    past = add_rehearsal(db, PAST)
    gone = add_profile(db, "Baixa", is_active=False)
    assert (
        client.post(
            f"/rehearsals/{past.id}/walk-ins", json={"user_id": str(gone.id)}, headers=h
        ).status_code
        == 404
    )


def test_validation_needs_everybody_marked(client, db, director, member):
    past = add_rehearsal(db, PAST)
    sign(db, past, member)  # still pending
    blocked = client.post(f"/rehearsals/{past.id}/validate", headers=headers(director))
    assert blocked.status_code == 409 and blocked.json()["detail"] == "pending_attendance"


def test_a_future_day_cannot_be_validated(client, day, director):
    assert (
        client.post(f"/rehearsals/{day.id}/validate", headers=headers(director)).status_code == 409
    )


def test_only_validated_days_count_and_the_member_cannot_mark_themselves(
    client, db, director, member
):
    past = add_rehearsal(db, PAST)
    sign(db, past, member, attended=True)
    h = headers(director)
    counters = lambda: next(  # noqa: E731
        r for r in client.get("/music/attendance", headers=h).json() if r["id"] == str(member.id)
    )["rehearsals_attended"]
    assert counters() == 0  # marked, but not validated yet
    client.post(f"/rehearsals/{past.id}/validate", headers=h)
    assert counters() == 1


def test_any_change_after_validation_sends_the_day_back_to_pending(client, db, director, member):
    past = add_rehearsal(db, PAST)
    sign(db, past, member, attended=True)
    h = headers(director)
    assert client.post(f"/rehearsals/{past.id}/validate", headers=h).json()["rehearsal"][
        "validated"
    ]
    changed = client.put(
        f"/rehearsals/{past.id}/signups/{member.id}/attendance", json={"attended": False}, headers=h
    )
    assert changed.json()["rehearsal"]["validated"] is False


def test_attendance_only_counts_rehearsals_of_the_current_year(client, db, director, member):
    from datetime import datetime

    old = add_rehearsal(db, date(2025, 11, 5), validated_at=datetime(2025, 11, 6, tzinfo=UTC))
    sign(db, old, member, attended=True)
    row = next(
        r
        for r in client.get("/music/attendance", headers=headers(director)).json()
        if r["id"] == str(member.id)
    )
    assert row["rehearsals_attended"] == 0


# --- what the member sees about their own attendance -----------------------------------------


def test_my_status_on_past_days(client, db, director, member):
    pending = add_rehearsal(db, date(2026, 12, 1))
    sign(db, pending, member)
    assert mine(client, pending, member)["me"]["status"] == "pending_validation"

    came = add_rehearsal(db, date(2026, 12, 2))
    sign(db, came, member, attended=True)
    client.post(f"/rehearsals/{came.id}/validate", headers=headers(director))
    assert mine_all(client, member, when="past")[str(came.id)]["me"]["status"] == "attended"

    missed = add_rehearsal(db, date(2026, 12, 3))
    sign(db, missed, member, attended=False)
    client.post(f"/rehearsals/{missed.id}/validate", headers=headers(director))
    assert mine_all(client, member, when="past")[str(missed.id)]["me"]["status"] == "absent"


def mine_all(client, person, when="all"):
    rows = client.get(f"/rehearsals?when={when}", headers=headers(person)).json()
    return {r["id"]: r for r in rows}


def test_profile_stats_and_director_flag(client, db, director, member):
    came = add_rehearsal(db, date(2026, 12, 2))
    sign(db, came, member, attended=True)
    client.post(f"/rehearsals/{came.id}/validate", headers=headers(director))
    stats = client.get("/me/stats", headers=headers(member)).json()
    assert stats["rehearsals_attended"] == 1 and stats["rehearsals_missing"] == 2
    assert client.get("/me", headers=headers(director)).json()["is_music_director"] is True
    assert client.get("/me", headers=headers(member)).json()["is_music_director"] is False


# --- cancelling ------------------------------------------------------------------------------


def test_a_director_cancels_and_reopens_a_day(client, db, day, director, member):
    anna = add_profile(db, "Anna")
    sign_up(client, day, anna)
    h = headers(director)

    cancelled = client.put(f"/rehearsals/{day.id}/cancel", headers=h)
    assert cancelled.status_code == 200 and cancelled.json()["cancelled"] is True
    assert mine(client, day, anna)["me"]["state"] == "cancelled"
    assert mine(client, day, member)["me"]["state"] == "cancelled"
    assert client.put(f"/rehearsals/{day.id}/cancel", headers=h).status_code == 200  # idempotent

    reopened = client.delete(f"/rehearsals/{day.id}/cancel", headers=h)
    assert reopened.status_code == 200 and reopened.json()["cancelled"] is False
    assert mine(client, day, anna)["me"]["state"] == "going"
    assert mine(client, day, member)["me"]["state"] == "open"


def test_nobody_can_sign_up_to_a_cancelled_day(client, db, day, director, member):
    client.put(f"/rehearsals/{day.id}/cancel", headers=headers(director))
    assert sign_up(client, day, member).status_code == 409
    response = client.put(
        f"/rehearsals/{day.id}/signups/{member.id}", headers=headers(director)
    )
    assert response.status_code == 409


def test_only_directors_cancel_and_validated_days_cannot_be_cancelled(
    client, db, day, director, member, admin
):
    for who in (member, admin):
        assert client.put(f"/rehearsals/{day.id}/cancel", headers=headers(who)).status_code == 403
        assert (
            client.delete(f"/rehearsals/{day.id}/cancel", headers=headers(who)).status_code == 403
        )
    done = add_rehearsal(db, PAST)
    sign(db, done, add_profile(db, "Anna"), attended=True)
    h = headers(director)
    assert client.post(f"/rehearsals/{done.id}/validate", headers=h).status_code == 200
    assert client.put(f"/rehearsals/{done.id}/cancel", headers=h).status_code == 409


def test_a_cancelled_day_cannot_be_validated_and_can_be_deleted(client, db, director):
    old = add_rehearsal(db, PAST)
    sign(db, old, add_profile(db, "Anna"), attended=True)
    h = headers(director)
    client.put(f"/rehearsals/{old.id}/cancel", headers=h)
    assert client.post(f"/rehearsals/{old.id}/validate", headers=h).status_code == 409
    assert client.delete(f"/rehearsals/{old.id}", headers=h).status_code == 204


def test_cancelling_tells_those_signed_up_by_push(client, db, day, director, pushbox):
    anna = add_profile(db, "Anna")
    quiet = add_profile(db, "Quiet", notify_rehearsals=False)
    sign_up(client, day, anna)
    sign_up(client, day, quiet)
    client.put(f"/rehearsals/{day.id}/cancel", headers=headers(director))
    assert pushbox.users() == [str(anna.id)] and pushbox.sent[0].title == "Assaig cancel·lat"
    client.put(f"/rehearsals/{day.id}/cancel", headers=headers(director))  # already cancelled
    assert len(pushbox.sent) == 1
