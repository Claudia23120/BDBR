from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    birthdays,
    comments,
    events,
    files,
    groups,
    health,
    internal,
    me,
    members,
    music,
    push,
    rehearsals,
    routes,
    users,
)
from app.core.settings import get_settings
from app.jobs import lifespan


def create_app() -> FastAPI:
    settings = get_settings()
    prefix = settings.effective_api_prefix
    app = FastAPI(
        title="BDBR Intranet API",
        lifespan=lifespan,
        # No public API docs in production: the intranet is private.
        docs_url=None if settings.is_prod else f"{prefix}/docs",
        redoc_url=None,
        openapi_url=None if settings.is_prod else f"{prefix}/openapi.json",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router, prefix=prefix)
    app.include_router(me.router, prefix=prefix)
    app.include_router(members.router, prefix=prefix)
    app.include_router(events.router, prefix=prefix)
    app.include_router(comments.router, prefix=prefix)
    app.include_router(files.router, prefix=prefix)
    app.include_router(birthdays.router, prefix=prefix)
    app.include_router(groups.router, prefix=prefix)
    app.include_router(rehearsals.router, prefix=prefix)
    app.include_router(music.router, prefix=prefix)
    app.include_router(internal.router, prefix=prefix)
    app.include_router(push.router, prefix=prefix)
    app.include_router(routes.router, prefix=prefix)
    app.include_router(users.router, prefix=prefix)
    return app


app = create_app()
