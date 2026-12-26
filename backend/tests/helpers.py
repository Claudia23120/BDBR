import time
import uuid
from datetime import UTC

import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from sqlalchemy.orm import Session

from app.models import Profile

ISSUER = "https://test.supabase.co/auth/v1"
SIGNING_KEY = ec.generate_private_key(ec.SECP256R1())


class FakeSupabaseAdmin:
    def __init__(self) -> None:
        self.invited: list[str] = []
        self.banned: dict[uuid.UUID, bool] = {}

    def invite(self, email: str) -> uuid.UUID:
        self.invited.append(email)
        return uuid.uuid4()

    def set_banned(self, user_id: uuid.UUID, banned: bool) -> None:
        self.banned[user_id] = banned

    def delete_user(self, user_id: uuid.UUID) -> None:
        pass


def make_token(user_id, *, key=None, exp_delta=3600, aud="authenticated", iss=ISSUER, **extra):
    now = int(time.time())
    claims = {"sub": str(user_id), "aud": aud, "iss": iss, "iat": now, "exp": now + exp_delta}
    claims.update(extra)
    return jwt.encode(claims, key or SIGNING_KEY, algorithm="ES256")


def add_profile(db: Session, name: str = "Anna", **kwargs) -> Profile:
    profile = Profile(
        id=kwargs.pop("id", uuid.uuid4()),
        email=kwargs.pop("email", f"{name.lower()}@example.org"),
        first_name=name,
        last_name="[Cognom]",
        phone=kwargs.pop("phone", "[Telèfon]"),
        **kwargs,
    )
    db.add(profile)
    db.commit()
    return profile


def headers(profile: Profile, **kwargs) -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token(profile.id, **kwargs)}"}


def add_event(db: Session, title: str = "Bolo", **kwargs):
    from datetime import date

    from app.models import Event

    event = Event(
        kind=kwargs.pop("kind", "bolo"),
        title=title,
        event_date=kwargs.pop("event_date", date(2027, 2, 13)),
        **kwargs,
    )
    db.add(event)
    db.commit()
    return event


class FakeStorage:
    """In-memory stand-in for R2: records what the API asks of it."""

    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, str]] = {}  # key -> (content, content type)
        self.deleted: list[str] = []
        self.presigned: list[dict] = []

    def put(self, key: str, content: bytes, content_type: str, size: int | None = None) -> None:
        self.objects[key] = (content, content_type)
        self._sizes = getattr(self, "_sizes", {})
        self._sizes[key] = size if size is not None else len(content)

    def presign_put(self, key: str, content_type: str, size: int) -> str:
        self.presigned.append({"key": key, "content_type": content_type, "size": size})
        return f"https://r2.test/{key}?signed=put"

    def presign_get(self, key: str, filename: str) -> str:
        return f"https://r2.test/{key}?signed=get&name={filename}"

    def stat(self, key: str):
        from app.services.storage import StoredObject

        if key not in self.objects:
            return None
        return StoredObject(self._sizes[key], self.objects[key][1])

    def read_head(self, key: str) -> bytes:
        return self.objects[key][0][:16]

    def delete(self, key: str) -> None:
        self.deleted.append(key)
        self.objects.pop(key, None)


class FakeMailbox:
    """Stands in for Resend: records every message that would have been sent."""

    def __init__(self) -> None:
        self.sent: list = []

    def send(self, messages) -> None:
        self.sent.extend(messages)

    def to(self) -> list[str]:
        return sorted(m.to for m in self.sent)


class FakePush:
    """Stands in for Web Push: records every notification that would have been sent."""

    def __init__(self) -> None:
        self.sent: list = []

    def send(self, messages) -> None:
        self.sent.extend(messages)

    def users(self) -> list:
        return sorted(str(m.user_id) for m in self.sent)


def add_group(db: Session, name: str = "Música", **kwargs):
    from app.models import Group
    from app.services.groups import slugify

    group = Group(slug=kwargs.pop("slug", slugify(name)), name=name, **kwargs)
    db.add(group)
    db.commit()
    return group


def join(db: Session, group, profile, director: bool = False):
    from app.models import GroupMember

    db.add(GroupMember(group_id=group.id, user_id=profile.id, is_director=director))
    db.commit()


def add_rehearsal(db: Session, day, **kwargs):
    from datetime import time

    from app.models import Rehearsal

    rehearsal = Rehearsal(
        rehearsal_date=day,
        start_time=kwargs.pop("start_time", time(20, 30)),
        location=kwargs.pop("location", "[Local d'assaig]"),
        **kwargs,
    )
    db.add(rehearsal)
    db.commit()
    return rehearsal


def sign(db: Session, rehearsal, profile, attended=None, walk_in=False):
    from app.models import RehearsalSignup

    db.add(
        RehearsalSignup(
            rehearsal_id=rehearsal.id, user_id=profile.id, attended=attended, walk_in=walk_in
        )
    )
    db.commit()


def make_regular(db: Session, profile, *, good_level: bool = True, attended: int = 3):
    """Give someone the yearly minimum (validated rehearsals this year) and "bon nivell".

    A regular titular has no priority: that is the only way to get one for tests.
    """
    from datetime import date, datetime

    from app.models import MusicMemberFlag

    for i in range(attended):
        past = add_rehearsal(
            db, date(2026, 1, 7 + 7 * i), validated_at=datetime(2026, 1, 8, tzinfo=UTC)
        )
        sign(db, past, profile, attended=True)
    if good_level:
        db.merge(MusicMemberFlag(user_id=profile.id, good_level=True))
        db.commit()


class FakeGeo:
    """Stand-in for Overpass and OpenRouteService. Queries are answered by `overpass_answers`
    (a function of the query text) and every call is counted, to check the cache."""

    def __init__(self) -> None:
        self.overpass_calls: list[str] = []
        self.directions_calls: list[list[tuple[float, float]]] = []
        self.overpass_answers = lambda query: {"elements": []}
        self.error = None  # a GeoServiceError to raise on every call

    def overpass(self, query: str) -> dict:
        self.overpass_calls.append(query)
        if self.error:
            raise self.error
        return self.overpass_answers(query)

    def directions(self, points):
        self.directions_calls.append(list(points))
        if self.error:
            raise self.error
        # Straight lines between the points, 1 km per leg
        return {
            "coordinates": [[lng, lat] for lat, lng in points],
            "distance_m": 1000.0 * (len(points) - 1),
        }


def way(name: str, lat: float = 41.40, lon: float = 2.17, **tags) -> dict:
    """An Overpass way as returned by `out tags center`."""
    return {
        "type": "way",
        "tags": {"name": name, "highway": "residential", **tags},
        "center": {"lat": lat, "lon": lon},
    }


def node(lat: float, lon: float) -> dict:
    return {"type": "node", "lat": lat, "lon": lon}
