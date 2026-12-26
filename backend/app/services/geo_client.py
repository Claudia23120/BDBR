"""The two external services behind the route maps, plus a database cache in front of them.

Overpass (OpenStreetMap data) tells us where streets cross; OpenRouteService draws the
walking route. Both have usage limits, so every answer is cached, and when a service is down
or says "too many requests" an older cached answer is still used.
"""
import hashlib
import json
import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Protocol

import httpx
from sqlalchemy.orm import Session

from app.core.settings import get_settings
from app.models import GeoCache

logger = logging.getLogger(__name__)

_TIMEOUT = 30
_USER_AGENT = "bdbr-intranet/1.0"


class GeoServiceError(Exception):
    """A failure of an external service. `code` is a stable key the frontend translates."""

    def __init__(self, code: str, status_code: int = 503) -> None:
        super().__init__(code)
        self.code = code
        self.status_code = status_code


class GeoClient(Protocol):
    def overpass(self, query: str) -> dict: ...

    def directions(self, points: list[tuple[float, float]]) -> dict:
        """Walking route through (lat, lng) points: {"coordinates": [[lng, lat]…], "distance_m"}."""
        ...


class HttpGeoClient:
    def overpass(self, query: str) -> dict:
        try:
            response = httpx.post(
                get_settings().overpass_url,
                data={"data": query},
                headers={"User-Agent": _USER_AGENT},
                timeout=_TIMEOUT,
            )
        except httpx.HTTPError as exc:
            logger.warning("Overpass request failed: %s", exc)
            raise GeoServiceError("overpass_unavailable") from exc
        if response.status_code == 429:
            raise GeoServiceError("overpass_rate_limited", 429)
        if response.status_code != 200:
            logger.warning("Overpass answered %s", response.status_code)
            raise GeoServiceError("overpass_unavailable")
        try:
            return response.json()
        except ValueError as exc:  # Overpass sends HTML when it is overloaded
            raise GeoServiceError("overpass_unavailable") from exc

    def directions(self, points: list[tuple[float, float]]) -> dict:
        settings = get_settings()
        if not settings.ors_configured:
            raise GeoServiceError("ors_not_configured")
        url = f"{settings.ors_base_url.rstrip('/')}/v2/directions/foot-walking/geojson"
        try:
            response = httpx.post(
                url,
                json={"coordinates": [[lng, lat] for lat, lng in points]},
                headers={"Authorization": settings.ors_api_key, "User-Agent": _USER_AGENT},
                timeout=_TIMEOUT,
            )
        except httpx.HTTPError as exc:
            logger.warning("OpenRouteService request failed: %s", exc)
            raise GeoServiceError("ors_unavailable") from exc
        if response.status_code == 429:
            raise GeoServiceError("ors_rate_limited", 429)
        if response.status_code in (400, 404):
            raise GeoServiceError("ors_no_route", 422)  # e.g. a point too far from any path
        if response.status_code != 200:
            logger.warning("OpenRouteService answered %s", response.status_code)
            raise GeoServiceError("ors_unavailable")
        try:
            feature = response.json()["features"][0]
            return {
                "coordinates": feature["geometry"]["coordinates"],
                "distance_m": feature["properties"]["summary"]["distance"],
            }
        except (ValueError, KeyError, IndexError) as exc:
            raise GeoServiceError("ors_unavailable") from exc


def get_geo_client() -> GeoClient:
    return HttpGeoClient()


def cache_key(*parts: object) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def _aware(moment: datetime) -> datetime:
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def cached(
    db: Session,
    key: str,
    fetch: Callable[[], dict],
    *,
    days: int | None = None,
    is_empty: Callable[[dict], bool] = lambda _value: False,
) -> dict:
    """Return the cached answer; otherwise fetch it. On a service failure, fall back to an
    expired answer if there is one. Empty answers are kept only a day, so a street added to
    OpenStreetMap shows up soon."""
    now = datetime.now(UTC)
    row = db.get(GeoCache, key)
    if row is not None and _aware(row.expires_at) > now:
        return row.value
    try:
        value = fetch()
    except GeoServiceError:
        if row is not None:
            logger.warning("Serving expired cache for %s", key[:12])
            return row.value
        raise
    ttl = 1 if is_empty(value) else (days or get_settings().geo_cache_days)
    expires = now + timedelta(days=ttl)
    if row is None:
        db.add(GeoCache(key=key, value=value, expires_at=expires))
    else:
        row.value, row.expires_at = value, expires
    db.commit()
    return value
