import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

PointKind = Literal["lluiment", "carretillada"]
MAX_LINE_COORDINATES = 5000


class LatLng(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class Place(LatLng):
    label: str = Field(default="", max_length=120)


class Stop(LatLng):
    """A place the walk goes through between start and end."""

    kind: Literal["crossing", "waypoint"]


class PointIn(LatLng):
    model_config = ConfigDict(str_strip_whitespace=True)

    kind: PointKind
    name: str = Field(default="", max_length=100)


class PointOut(PointIn):
    id: uuid.UUID


class RouteIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    city: str = Field(default="Barcelona", min_length=1, max_length=80)
    start: Place
    end: Place
    streets: list[str] = Field(default_factory=list, max_length=30)
    waypoints: list[Stop] = Field(default_factory=list, max_length=48)
    geojson: dict
    points: list[PointIn] = Field(default_factory=list, max_length=100)

    @field_validator("streets")
    @classmethod
    def _clean_streets(cls, streets: list[str]) -> list[str]:
        return [s.strip()[:100] for s in streets if s.strip()]

    @field_validator("geojson")
    @classmethod
    def _line_string(cls, geometry: dict) -> dict:
        return validate_line_string(geometry)


def validate_line_string(geometry: dict) -> dict:
    coordinates = geometry.get("coordinates")
    if geometry.get("type") != "LineString" or not isinstance(coordinates, list):
        raise ValueError("geojson must be a LineString")
    if not 2 <= len(coordinates) <= MAX_LINE_COORDINATES:
        raise ValueError("geojson has an invalid number of coordinates")
    for position in coordinates:
        ok = (
            isinstance(position, list)
            and len(position) >= 2
            and all(isinstance(v, int | float) and not isinstance(v, bool) for v in position[:2])
            and -180 <= position[0] <= 180
            and -90 <= position[1] <= 90
        )
        if not ok:
            raise ValueError("geojson coordinates must be [lng, lat]")
    return {"type": "LineString", "coordinates": [list(p[:2]) for p in coordinates]}


class RouteOut(BaseModel):
    id: uuid.UUID
    event_id: uuid.UUID
    city: str
    start: Place
    end: Place
    streets: list[str]
    waypoints: list[Stop]
    geojson: dict
    distance_m: float
    points: list[PointOut]
    updated_at: datetime | None


# --- tools for the editor ---------------------------------------------------------------------


class CrossingsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    city: str = Field(default="Barcelona", min_length=1, max_length=80)
    streets: list[str] = Field(min_length=1, max_length=30)

    @field_validator("streets")
    @classmethod
    def _each_street(cls, streets: list[str]) -> list[str]:
        cleaned = [s.strip() for s in streets]
        if any(not s or len(s) > 100 for s in cleaned):
            raise ValueError("every street needs a name of up to 100 characters")
        return cleaned


class StreetResult(BaseModel):
    query: str
    # ok: found | not_found: nothing with that name | ambiguous: several, see suggestions
    status: Literal["ok", "not_found", "ambiguous"]
    name: str | None = None
    is_square: bool = False
    suggestions: list[str] = Field(default_factory=list)


class PairResult(BaseModel):
    from_index: int
    to_index: int
    # ok: one crossing | multiple: the admin chooses | none: they do not meet
    # unknown: one of the two streets was not found
    status: Literal["ok", "multiple", "none", "unknown"]
    options: list[LatLng] = Field(default_factory=list)


class CrossingsOut(BaseModel):
    streets: list[StreetResult]
    pairs: list[PairResult]


class TraceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    points: list[LatLng] = Field(min_length=2, max_length=50)


class TraceOut(BaseModel):
    geojson: dict
    distance_m: float
