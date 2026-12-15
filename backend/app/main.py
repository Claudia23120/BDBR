from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    birthdays,
    events,
    files,
    groups,
    health,
    me,
    members,
    music,
    rehearsals,
    users,
)
from app.core.settings import get_settings
from app.jobs import lifespan


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="BDBR Intranet API",
        lifespan=lifespan,
        # No public API docs in production: the intranet is private.
        docs_url=None if settings.is_prod else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_prod else "/openapi.json",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(me.router)
    app.include_router(members.router)
    app.include_router(events.router)
    app.include_router(files.router)
    app.include_router(birthdays.router)
    app.include_router(groups.router)
    app.include_router(rehearsals.router)
    app.include_router(music.router)
    app.include_router(users.router)
    return app


app = create_app()
