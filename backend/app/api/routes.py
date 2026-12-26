import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import AdminUser, CurrentUser
from app.db import get_db
from app.models import Event, EventRoute, EventRoutePoint
from app.schemas.routes import (
    CrossingsOut,
    CrossingsRequest,
    PointOut,
    RouteIn,
    RouteOut,
    TraceOut,
    TraceRequest,
)
from app.services import routing
from app.services.geo_client import GeoClient, GeoServiceError, get_geo_client
from app.services.routing import line_length_m

router = APIRouter(tags=["routes"])
Db = Annotated[Session, Depends(get_db)]
Geo = Annotated[GeoClient, Depends(get_geo_client)]


def _bolo(db: Session, event_id: uuid.UUID) -> Event:
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    return event


def _route_of(db: Session, event_id: uuid.UUID) -> EventRoute | None:
    return db.scalar(select(EventRoute).where(EventRoute.event_id == event_id))


def _out(route: EventRoute) -> RouteOut:
    return RouteOut(
        id=route.id,
        event_id=route.event_id,
        city=route.city,
        start=route.start,
        end=route.end,
        streets=route.streets,
        waypoints=route.waypoints,
        geojson=route.geojson,
        distance_m=route.distance_m,
        points=[
            PointOut(id=p.id, kind=p.kind, lat=p.lat, lng=p.lng, name=p.name)
            for p in route.points
        ],
        updated_at=route.updated_at,
    )


def _service_errors(call):
    """Turn a failure of Overpass or OpenRouteService into a clean, translatable API error."""
    try:
        return call()
    except GeoServiceError as exc:
        raise HTTPException(exc.status_code, exc.code) from exc


# --- the route of a bolo -----------------------------------------------------------------------


@router.get("/events/{event_id}/route", response_model=RouteOut | None)
def get_route(event_id: uuid.UUID, user: CurrentUser, db: Db):
    """Any member can look at the route; there is simply none until the junta adds one."""
    _bolo(db, event_id)
    route = _route_of(db, event_id)
    return _out(route) if route else None


@router.put("/events/{event_id}/route", response_model=RouteOut)
def save_route(event_id: uuid.UUID, payload: RouteIn, admin: AdminUser, db: Db):
    event = _bolo(db, event_id)
    if event.kind != "bolo":
        raise HTTPException(status.HTTP_409_CONFLICT, "Only bolos have a route")
    route = _route_of(db, event.id) or EventRoute(event_id=event.id)
    route.city = payload.city
    route.start = payload.start.model_dump()
    route.end = payload.end.model_dump()
    route.streets = payload.streets
    route.waypoints = [w.model_dump() for w in payload.waypoints]
    route.geojson = payload.geojson
    # Computed here, never taken from the client
    route.distance_m = round(line_length_m(payload.geojson["coordinates"]), 1)
    route.updated_by = admin.id
    route.points = [
        EventRoutePoint(position=i, **p.model_dump()) for i, p in enumerate(payload.points)
    ]
    db.add(route)
    db.commit()
    db.refresh(route)
    return _out(route)


@router.delete("/events/{event_id}/route", status_code=status.HTTP_204_NO_CONTENT)
def delete_route(event_id: uuid.UUID, admin: AdminUser, db: Db):
    _bolo(db, event_id)
    route = _route_of(db, event_id)
    if route is not None:
        db.delete(route)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- tools for the editor (they spend the quota of the external services: admins only) --------


@router.post("/route-tools/crossings", response_model=CrossingsOut)
def crossings(payload: CrossingsRequest, admin: AdminUser, db: Db, geo: Geo):
    return _service_errors(
        lambda: routing.find_crossings(db, geo, payload.city, payload.streets)
    )


@router.post("/route-tools/trace", response_model=TraceOut)
def trace(payload: TraceRequest, admin: AdminUser, db: Db, geo: Geo):
    return _service_errors(lambda: routing.trace_route(db, geo, payload.points))
