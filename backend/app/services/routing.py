"""Street lookup, crossings between consecutive streets and the walking route."""
import math
import re
import unicodedata

from sqlalchemy.orm import Session

from app.schemas.routes import CrossingsOut, LatLng, PairResult, StreetResult, TraceOut
from app.services.geo_client import GeoClient, cache_key, cached

# Crossings closer than this are the same place (a square's ring road has many shared nodes)
MERGE_RADIUS_M = 25
MAX_SUGGESTIONS = 6

_TYPE_WORDS = (
    r"carrer|calle|passeig|paseo|avinguda|avenida|av|avda|placa|plaza|pl|ronda|rambla|"
    r"travessera|travesera|via|passatge|pasaje|carretera|ctra|cami|camino|ptge"
)
_TYPE_RE = re.compile(rf"^(?:{_TYPE_WORDS})\b\.?\s*")
_ARTICLE_RE = re.compile(r"^(?:de la|de l'|de les|dels|del|de|d'|la|el|els|les|l')\s*")
_SQUARE_RE = re.compile(r"^(pla[cç]a|plaza|pl\.?)\b", re.IGNORECASE)

_ACCENTS = {
    "a": "aàáâä", "e": "eèéêë", "i": "iìíîï", "o": "oòóôö", "u": "uùúûü", "c": "cç", "n": "nñ",
}


def _strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def normalize_street(name: str) -> str:
    """'Carrer de Verdi' -> 'verdi', so 'Verdi' and 'carrer verdi' mean the same street."""
    text = _strip_accents(name).lower().replace("·", ".").strip()
    text = re.sub(r"\s+", " ", text)
    text = _TYPE_RE.sub("", text, count=1).strip()
    text = _ARTICLE_RE.sub("", text, count=1).strip()
    return text


def _accent_regex(text: str) -> str:
    """A regex matching `text` whatever its accents, safe to put in an Overpass string."""
    out = []
    for char in _strip_accents(text).lower():
        if char in _ACCENTS:
            out.append(f"[{_ACCENTS[char]}{_ACCENTS[char].upper()}]")
        elif char.isalnum() or char == " ":
            out.append(char)
        else:
            out.append("." if char != "'" else "['’]")
    return "".join(out)


def _ql_string(value: str) -> str:
    """Escape a value for an Overpass QL string literal."""
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _area(city: str) -> str:
    return (
        f'area["boundary"="administrative"]["admin_level"="8"]["name"="{_ql_string(city)}"]->.c;'
    )


def haversine_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distance in metres between two (lat, lng) points."""
    lat1, lng1, lat2, lng2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + (
        math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    )
    return 2 * 6371000 * math.asin(math.sqrt(h))


def line_length_m(coordinates: list[list[float]]) -> float:
    """Length of a GeoJSON [lng, lat] line."""
    pairs = zip(coordinates, coordinates[1:], strict=False)
    return sum(haversine_m((a[1], a[0]), (b[1], b[0])) for a, b in pairs)


# --- streets ----------------------------------------------------------------------------------


def _fetch_street(db: Session, client: GeoClient, city: str, query: str) -> dict:
    core = normalize_street(query)
    if not core:
        return {"elements": []}
    rx = _ql_string(_accent_regex(core))
    ql = (
        f"[out:json][timeout:25];{_area(city)}"
        f'(way(area.c)["highway"]["name"~"{rx}",i];'
        f'way(area.c)["place"="square"]["name"~"{rx}",i];);out tags center;'
    )
    return cached(
        db,
        cache_key("street", city.lower(), core),
        lambda: client.overpass(ql),
        is_empty=lambda v: not v.get("elements"),
    )


def resolve_street(db: Session, client: GeoClient, city: str, query: str) -> StreetResult:
    data = _fetch_street(db, client, city, query)
    names: dict[str, dict] = {}  # name -> {"square": bool, "center": {...}}
    for element in data.get("elements", []):
        tags = element.get("tags", {})
        name = tags.get("name")
        if not name:
            continue
        entry = names.setdefault(name, {"square": False, "center": element.get("center")})
        if tags.get("place") == "square" or _SQUARE_RE.match(name):
            entry["square"] = True
    wanted = normalize_street(query)
    exact = [n for n in names if normalize_street(n) == wanted]
    if len(exact) == 1 or (not exact and len(names) == 1):
        name = exact[0] if exact else next(iter(names))
        return StreetResult(query=query, status="ok", name=name, is_square=names[name]["square"])
    if not names:
        return StreetResult(query=query, status="not_found")
    options = sorted(exact or names)[:MAX_SUGGESTIONS]
    return StreetResult(query=query, status="ambiguous", suggestions=options)


# --- crossings --------------------------------------------------------------------------------


def _ways(name: str, var: str) -> str:
    n = _ql_string(name)
    return (
        f'(way(area.c)["highway"]["name"="{n}"];way(area.c)["place"="square"]["name"="{n}"];)'
        f"->.{var};"
    )


def _cluster(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Merge points closer than MERGE_RADIUS_M, keeping the first of each group."""
    kept: list[tuple[float, float]] = []
    for point in points:
        if all(haversine_m(point, other) > MERGE_RADIUS_M for other in kept):
            kept.append(point)
    return kept


def _fetch_crossings(
    db: Session, client: GeoClient, city: str, a: str, b: str
) -> list[tuple[float, float]]:
    ql = (
        f"[out:json][timeout:25];{_area(city)}{_ways(a, 'a')}{_ways(b, 'b')}"
        "node(w.a)(w.b);out;"
    )
    data = cached(
        db,
        cache_key("cross", city.lower(), sorted([a, b])),
        lambda: client.overpass(ql),
        is_empty=lambda v: not v.get("elements"),
    )
    nodes = [(e["lat"], e["lon"]) for e in data.get("elements", []) if e.get("type") == "node"]
    return _cluster(sorted(nodes))


def _square_center(db: Session, client: GeoClient, city: str, query: str) -> tuple[float, float]:
    """Where a square is, for when a street meets it without sharing a node with its outline."""
    for element in _fetch_street(db, client, city, query).get("elements", []):
        center = element.get("center")
        if center:
            return center["lat"], center["lon"]
    raise LookupError(query)


def find_crossings(
    db: Session, client: GeoClient, city: str, streets: list[str]
) -> CrossingsOut:
    results = [resolve_street(db, client, city, s) for s in streets]
    pairs: list[PairResult] = []
    for i in range(len(results) - 1):
        first, second = results[i], results[i + 1]
        if first.status != "ok" or second.status != "ok":
            pairs.append(PairResult(from_index=i, to_index=i + 1, status="unknown"))
            continue
        nodes = _fetch_crossings(db, client, city, first.name, second.name)
        if not nodes and (first.is_square or second.is_square):
            # A plaza is an area: the street may end at its edge without a shared node
            square = first if first.is_square else second
            try:
                nodes = [_square_center(db, client, city, square.name)]
            except LookupError:
                nodes = []
        status = "none" if not nodes else "ok" if len(nodes) == 1 else "multiple"
        pairs.append(
            PairResult(
                from_index=i,
                to_index=i + 1,
                status=status,
                options=[LatLng(lat=lat, lng=lng) for lat, lng in nodes],
            )
        )
    return CrossingsOut(streets=results, pairs=pairs)


# --- walking route ----------------------------------------------------------------------------


def trace_route(db: Session, client: GeoClient, points: list[LatLng]) -> TraceOut:
    coords = [(round(p.lat, 6), round(p.lng, 6)) for p in points]
    route = cached(
        db,
        cache_key("route", coords),
        lambda: client.directions(coords),
        days=7,
    )
    return TraceOut(
        geojson={"type": "LineString", "coordinates": route["coordinates"]},
        distance_m=round(route["distance_m"], 1),
    )
