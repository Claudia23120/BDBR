from datetime import UTC, datetime, timedelta

import pytest

from app.models import Event, EventRoute, GeoCache
from app.services import routing
from app.services.geo_client import GeoServiceError
from tests.helpers import add_event, add_profile, headers, node, way

LINE = {"type": "LineString", "coordinates": [[2.17, 41.40], [2.171, 41.401], [2.172, 41.402]]}


def route_body(**overrides):
    body = {
        "city": "Barcelona",
        "start": {"lat": 41.40, "lng": 2.17, "label": "Sortida"},
        "end": {"lat": 41.402, "lng": 2.172, "label": ""},
        "streets": ["Verdi", "Torrent de l'Olla"],
        "waypoints": [{"lat": 41.401, "lng": 2.171, "kind": "crossing"}],
        "geojson": LINE,
        "points": [
            {"kind": "lluiment", "lat": 41.4005, "lng": 2.1705, "name": "Plaça"},
            {"kind": "carretillada", "lat": 41.4015, "lng": 2.1715},
            {"kind": "lluiment", "lat": 41.4018, "lng": 2.1718},
        ],
    }
    body.update(overrides)
    return body


def url(event):
    return f"/events/{event.id}/route"


# --- permissions: enforced by the backend, not by hiding buttons --------------------------------


def test_everything_requires_login(client, db):
    event = add_event(db)
    assert client.get(url(event)).status_code == 401
    assert client.put(url(event), json=route_body()).status_code == 401
    assert client.delete(url(event)).status_code == 401
    assert client.post("/route-tools/crossings", json={"streets": ["A"]}).status_code == 401
    assert client.post("/route-tools/trace", json={"points": []}).status_code == 401


def test_a_normal_member_can_only_read(client, db, member, admin):
    event = add_event(db)
    h = headers(member)
    assert client.get(url(event), headers=h).json() is None  # no route yet, not an error
    assert client.put(url(event), json=route_body(), headers=h).status_code == 403
    assert client.delete(url(event), headers=h).status_code == 403
    tools = [
        ("/route-tools/crossings", {"streets": ["A", "B"]}),
        ("/route-tools/trace", {"points": [{"lat": 1, "lng": 1}, {"lat": 2, "lng": 2}]}),
    ]
    for path, body in tools:
        assert client.post(path, json=body, headers=h).status_code == 403

    assert client.put(url(event), json=route_body(), headers=headers(admin)).status_code == 200
    seen = client.get(url(event), headers=h).json()
    assert seen["streets"] == ["Verdi", "Torrent de l'Olla"]
    assert len(seen["points"]) == 3


def test_an_inactive_admin_is_refused(client, db):
    event = add_event(db)
    gone = add_profile(db, "Gone", role="admin", is_active=False)
    assert client.put(url(event), json=route_body(), headers=headers(gone)).status_code == 403


def test_role_claims_in_the_token_do_not_grant_admin(client, db, member):
    event = add_event(db)
    h = headers(member, role="admin", app_metadata={"role": "admin"})
    assert client.put(url(event), json=route_body(), headers=h).status_code == 403


def test_migration_protects_the_tables_with_rls_policies():
    from pathlib import Path

    sql = Path("migrations/versions/0014_event_routes.py").read_text()
    assert "ENABLE ROW LEVEL SECURITY" in sql
    for table in ("event_routes", "event_route_points", "geo_cache"):
        assert f'"{table}"' in sql
    assert "FOR SELECT TO authenticated" in sql and "public.is_admin()" in sql
    assert "WITH CHECK (public.is_admin())" in sql


# --- saving, reading, deleting ---------------------------------------------------------------


def test_admin_saves_reads_replaces_and_deletes_a_route(client, db, admin):
    event = add_event(db)
    h = headers(admin)
    saved = client.put(url(event), json=route_body(), headers=h)
    assert saved.status_code == 200
    data = saved.json()
    assert [p["kind"] for p in data["points"]] == ["lluiment", "carretillada", "lluiment"]
    assert data["waypoints"][0]["kind"] == "crossing"
    assert data["geojson"]["type"] == "LineString"

    # One route per bolo: saving again replaces it, points included
    again = client.put(
        url(event), json=route_body(points=[{"kind": "carretillada", "lat": 41.4, "lng": 2.17}]),
        headers=h,
    ).json()
    assert again["id"] == data["id"] and len(again["points"]) == 1
    assert db.query(EventRoute).count() == 1

    assert client.delete(url(event), headers=h).status_code == 204
    assert client.get(url(event), headers=h).json() is None
    assert client.delete(url(event), headers=h).status_code == 204  # idempotent


def test_distance_is_computed_by_the_server(client, db, admin):
    event = add_event(db)
    body = route_body(distance_m=999999)  # ignored: extra fields are refused
    assert client.put(url(event), json=body, headers=headers(admin)).status_code == 422
    data = client.put(url(event), json=route_body(), headers=headers(admin)).json()
    assert 200 < data["distance_m"] < 400  # ~ 0.0045° of latitude + longitude


def test_meetings_have_no_route(client, db, admin):
    meeting = add_event(db, kind="meeting")
    assert client.put(url(meeting), json=route_body(), headers=headers(admin)).status_code == 409


def test_unknown_event_is_404(client, admin):
    missing = "00000000-0000-0000-0000-000000000000"
    assert client.get(f"/events/{missing}/route", headers=headers(admin)).status_code == 404


def test_deleting_the_event_deletes_its_route(client, db, admin):
    event = add_event(db)
    client.put(url(event), json=route_body(), headers=headers(admin))
    db.expire_all()  # a request has its own session in production
    db.delete(db.get(Event, event.id))
    db.commit()
    assert db.query(EventRoute).count() == 0


@pytest.mark.parametrize(
    "change",
    [
        {"points": [{"kind": "porra", "lat": 1, "lng": 1}]},
        {"points": [{"kind": "lluiment", "lat": 91, "lng": 1}]},
        {"points": [{"kind": "lluiment", "lat": 1, "lng": 181}]},
        {"points": [{"kind": "lluiment", "lat": 1, "lng": 1, "name": "x" * 101}]},
        {"geojson": {"type": "Point", "coordinates": [2, 41]}},
        {"geojson": {"type": "LineString", "coordinates": [[2.17, 41.4]]}},
        {"geojson": {"type": "LineString", "coordinates": [[2.17, 41.4], [500, 41.4]]}},
        {"geojson": {"type": "LineString", "coordinates": [["a", 41.4], [2, 41.4]]}},
        {"waypoints": [{"lat": 41, "lng": 2, "kind": "other"}]},
        {"start": {"lat": "x", "lng": 2}},
    ],
)
def test_invalid_routes_are_rejected(client, db, admin, change):
    event = add_event(db)
    response = client.put(url(event), json=route_body(**change), headers=headers(admin))
    assert response.status_code == 422


def test_several_points_of_each_kind_and_their_order_are_kept(client, db, admin):
    event = add_event(db)
    points = [{"kind": k, "lat": 41.4 + i / 1000, "lng": 2.17, "name": f"p{i}"}
              for i, k in enumerate(["carretillada", "lluiment", "carretillada", "lluiment"])]
    data = client.put(url(event), json=route_body(points=points), headers=headers(admin)).json()
    assert [p["name"] for p in data["points"]] == ["p0", "p1", "p2", "p3"]
    assert [p["kind"] for p in data["points"]].count("lluiment") == 2


def test_the_admin_can_move_retype_and_remove_points(client, db, admin):
    event = add_event(db)
    h = headers(admin)
    client.put(url(event), json=route_body(), headers=h)
    edited = route_body(points=[
        {"kind": "carretillada", "lat": 41.41, "lng": 2.18, "name": "Mogut i canviat"},
    ])
    (point,) = client.put(url(event), json=edited, headers=h).json()["points"]
    assert point["kind"] == "carretillada" and point["lat"] == 41.41
    assert client.put(url(event), json=route_body(points=[]), headers=h).json()["points"] == []


# --- street names and crossings -------------------------------------------------------------


@pytest.mark.parametrize(
    ("typed", "osm"),
    [
        ("Verdi", "Carrer de Verdi"),
        ("carrer verdi", "Carrer de Verdi"),
        ("Gran de Gràcia", "Carrer Gran de Gràcia"),
        ("gran de gracia", "Carrer Gran de Gràcia"),
        ("Còrsega", "Carrer de Còrsega"),
        ("passeig de Gràcia", "Passeig de Gràcia"),
        ("Sant Joan", "Passeig de Sant Joan"),
    ],
)
def test_street_names_are_compared_without_prefix_or_accents(typed, osm):
    assert routing.normalize_street(typed) == routing.normalize_street(osm)


def test_the_regex_sent_to_overpass_is_escaped():
    assert routing._ql_string('a"b\\c') == 'a\\"b\\\\c'
    assert "(" not in routing._accent_regex("a(b)") and "*" not in routing._accent_regex("a*")


def streets_answer(**streets):
    """Overpass fake: street lookups return `streets`; crossing queries return nodes."""

    def answer(query):
        if "node(w.a)(w.b)" in query:
            for (a, b), nodes in answer.crossings.items():
                if f'"{a}"' in query and f'"{b}"' in query:
                    return {"elements": nodes}
            return {"elements": []}
        for needle, ways in streets.items():
            if routing._accent_regex(needle) in query:
                return {"elements": ways}
        return {"elements": []}

    answer.crossings = {}
    return answer


def crossings(client, admin, streets):
    return client.post(
        "/route-tools/crossings", json={"streets": streets}, headers=headers(admin)
    )


def test_one_crossing_between_consecutive_streets(client, geo, admin):
    olla = way("Carrer del Torrent de l'Olla")
    answer = streets_answer(verdi=[way("Carrer de Verdi")], olla=[olla])
    answer.crossings[("Carrer de Verdi", "Carrer del Torrent de l'Olla")] = [node(41.4, 2.16)]
    geo.overpass_answers = answer
    data = crossings(client, admin, ["Verdi", "Torrent de l'Olla"]).json()
    assert [s["status"] for s in data["streets"]] == ["ok", "ok"]
    assert data["streets"][0]["name"] == "Carrer de Verdi"
    (pair,) = data["pairs"]
    assert pair["status"] == "ok" and pair["options"] == [{"lat": 41.4, "lng": 2.16}]


def test_streets_that_do_not_cross(client, geo, admin):
    geo.overpass_answers = streets_answer(
        verdi=[way("Carrer de Verdi")], olla=[way("Carrer de l'Olla")]
    )
    (pair,) = crossings(client, admin, ["Verdi", "Olla"]).json()["pairs"]
    assert pair["status"] == "none" and pair["options"] == []


def test_streets_that_cross_several_times_let_the_admin_choose(client, geo, admin):
    answer = streets_answer(a=[way("Carrer A")], b=[way("Carrer B")])
    answer.crossings[("Carrer A", "Carrer B")] = [node(41.40, 2.17), node(41.41, 2.18)]
    geo.overpass_answers = answer
    (pair,) = crossings(client, admin, ["A", "B"]).json()["pairs"]
    assert pair["status"] == "multiple" and len(pair["options"]) == 2


def test_nodes_a_few_metres_apart_count_as_one_crossing(client, geo, admin):
    answer = streets_answer(a=[way("Carrer A")], b=[way("Carrer B")])
    answer.crossings[("Carrer A", "Carrer B")] = [node(41.40000, 2.17000), node(41.40005, 2.17005)]
    geo.overpass_answers = answer
    (pair,) = crossings(client, admin, ["A", "B"]).json()["pairs"]
    assert pair["status"] == "ok"


def test_street_not_found(client, geo, admin):
    geo.overpass_answers = streets_answer(verdi=[way("Carrer de Verdi")])
    data = crossings(client, admin, ["Verdi", "Carrer inexistent"]).json()
    assert data["streets"][1]["status"] == "not_found"
    assert data["pairs"][0]["status"] == "unknown"


def test_ambiguous_street_offers_suggestions(client, geo, admin):
    geo.overpass_answers = streets_answer(
        gran=[way("Gran Via de les Corts Catalanes"), way("Carrer Gran de Gràcia")]
    )
    (street,) = crossings(client, admin, ["Gran"]).json()["streets"]
    assert street["status"] == "ambiguous"
    assert "Carrer Gran de Gràcia" in street["suggestions"]


def test_an_exact_name_wins_over_longer_matches(client, geo, admin):
    geo.overpass_answers = streets_answer(
        sants=[way("Carrer de Sants"), way("Carrer de Sants Màrtirs")]
    )
    (street,) = crossings(client, admin, ["Sants"]).json()["streets"]
    assert street["status"] == "ok" and street["name"] == "Carrer de Sants"


def test_a_square_is_found_and_street_meets_it_at_its_centre(client, geo, admin):
    plaza = way("Plaça del Sol", 41.3999, 2.1561, place="square")
    geo.overpass_answers = streets_answer(sol=[plaza], verdi=[way("Carrer de Verdi")])
    data = crossings(client, admin, ["Verdi", "Plaça del Sol"]).json()
    assert data["streets"][1]["is_square"] is True
    (pair,) = data["pairs"]  # no shared node with the outline: the centre of the plaza is used
    assert pair["status"] == "ok" and pair["options"] == [{"lat": 41.3999, "lng": 2.1561}]


def test_a_street_named_plaza_counts_as_a_square_even_without_the_tag(client, geo, admin):
    geo.overpass_answers = streets_answer(sol=[way("Plaça del Sol")])
    (street,) = crossings(client, admin, ["Plaça del Sol"]).json()["streets"]
    assert street["is_square"] is True


def test_crossing_validation(client, admin):
    h = headers(admin)
    assert client.post("/route-tools/crossings", json={"streets": []}, headers=h).status_code == 422
    blank = {"streets": [" "]}
    assert client.post("/route-tools/crossings", json=blank, headers=h).status_code == 422
    too_long = {"streets": ["x" * 101]}
    assert client.post("/route-tools/crossings", json=too_long, headers=h).status_code == 422


# --- the walking route -----------------------------------------------------------------------


def test_trace_returns_a_line_and_its_distance(client, geo, admin):
    body = {"points": [{"lat": 41.4, "lng": 2.17}, {"lat": 41.41, "lng": 2.18}]}
    data = client.post("/route-tools/trace", json=body, headers=headers(admin)).json()
    assert data["geojson"]["coordinates"][0] == [2.17, 41.4]
    assert data["distance_m"] == 1000


@pytest.mark.parametrize("count", [0, 1, 51])
def test_trace_needs_between_two_and_fifty_points(client, admin, count):
    body = {"points": [{"lat": 41.4, "lng": 2.17}] * count}
    assert client.post("/route-tools/trace", json=body, headers=headers(admin)).status_code == 422


# --- cache and failures of the external services -------------------------------------------------


def test_repeated_lookups_do_not_call_the_services_again(client, geo, admin):
    geo.overpass_answers = streets_answer(verdi=[way("Carrer de Verdi")])
    crossings(client, admin, ["Verdi"])
    crossings(client, admin, ["carrer VERDI"])  # same street, written differently
    assert len(geo.overpass_calls) == 1
    body = {"points": [{"lat": 41.4, "lng": 2.17}, {"lat": 41.41, "lng": 2.18}]}
    for _ in range(3):
        client.post("/route-tools/trace", json=body, headers=headers(admin))
    assert len(geo.directions_calls) == 1


def test_an_expired_answer_is_used_when_the_service_fails(client, geo, db, admin):
    geo.overpass_answers = streets_answer(verdi=[way("Carrer de Verdi")])
    crossings(client, admin, ["Verdi"])
    for row in db.query(GeoCache):
        row.expires_at = datetime.now(UTC) - timedelta(days=1)
    db.commit()
    geo.error = GeoServiceError("overpass_unavailable")
    response = crossings(client, admin, ["Verdi"])
    assert response.status_code == 200 and response.json()["streets"][0]["status"] == "ok"


def test_empty_answers_expire_sooner_than_real_ones(client, geo, db, admin):
    crossings(client, admin, ["Inexistent"])
    (row,) = db.query(GeoCache).all()
    expires = row.expires_at.replace(tzinfo=UTC)
    assert expires - datetime.now(UTC) < timedelta(days=2)


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (GeoServiceError("overpass_rate_limited", 429), 429),
        (GeoServiceError("overpass_unavailable"), 503),
    ],
)
def test_overpass_failures_are_clean_errors(client, geo, admin, error, status):
    geo.error = error
    response = crossings(client, admin, ["Verdi"])
    assert response.status_code == status and response.json()["detail"] == error.code


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (GeoServiceError("ors_rate_limited", 429), 429),
        (GeoServiceError("ors_not_configured"), 503),
        (GeoServiceError("ors_no_route", 422), 422),
    ],
)
def test_ors_failures_are_clean_errors(client, geo, admin, error, status):
    geo.error = error
    body = {"points": [{"lat": 41.4, "lng": 2.17}, {"lat": 41.41, "lng": 2.18}]}
    response = client.post("/route-tools/trace", json=body, headers=headers(admin))
    assert response.status_code == status and response.json()["detail"] == error.code
