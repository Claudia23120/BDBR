import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

POINT_KINDS = ("lluiment", "carretillada")

# JSONB on Postgres (Supabase), plain JSON elsewhere (the tests run on SQLite)
Json = JSON().with_variant(JSONB(), "postgresql")


class EventRoute(Base):
    """The walking route of a bolo. One per bolo."""

    __tablename__ = "event_routes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("events.id", ondelete="CASCADE"), unique=True
    )
    city: Mapped[str] = mapped_column(String, default="Barcelona")
    start: Mapped[dict] = mapped_column(Json)  # {"lat", "lng", "label"}
    end: Mapped[dict] = mapped_column(Json)
    streets: Mapped[list] = mapped_column(Json, default=list)  # names, in walking order
    # Ordered stops between start and end: {"lat", "lng", "kind": "crossing" | "waypoint"}
    waypoints: Mapped[list] = mapped_column(Json, default=list)
    geojson: Mapped[dict] = mapped_column(Json)  # LineString geometry
    distance_m: Mapped[float] = mapped_column(Float, default=0)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("profiles.id"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    points: Mapped[list["EventRoutePoint"]] = relationship(
        cascade="all, delete-orphan",
        order_by="EventRoutePoint.position",
        back_populates="route",
    )


class EventRoutePoint(Base):
    """An important point along the route: a "lluïment" or a "carretillada"."""

    __tablename__ = "event_route_points"
    __table_args__ = (
        CheckConstraint("kind in ('lluiment','carretillada')", name="ck_route_points_kind"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    route_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("event_routes.id", ondelete="CASCADE")
    )
    position: Mapped[int] = mapped_column(Integer, default=0)
    kind: Mapped[str] = mapped_column(String)
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    name: Mapped[str] = mapped_column(String, default="", server_default="")

    route: Mapped[EventRoute] = relationship(back_populates="points")


class GeoCache(Base):
    """Answers of Overpass and OpenRouteService, so repeated lookups spend no quota."""

    __tablename__ = "geo_cache"

    key: Mapped[str] = mapped_column(String, primary_key=True)
    value: Mapped[dict] = mapped_column(Json)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
