from datetime import date
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core import auth, clock
from app.db import Base, get_db
from app.main import app
from app.models import Profile
from app.services.email import get_email_sender
from app.services.geo_client import get_geo_client
from app.services.push import get_push_sender
from app.services.storage import get_optional_storage, get_storage
from app.services.supabase_admin import get_supabase_admin
from tests.helpers import (
    SIGNING_KEY,
    FakeGeo,
    FakeMailbox,
    FakePush,
    FakeStorage,
    FakeSupabaseAdmin,
    add_profile,
)


@pytest.fixture
def db() -> Session:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as session:
        yield session


@pytest.fixture
def fake_auth() -> FakeSupabaseAdmin:
    return FakeSupabaseAdmin()


@pytest.fixture
def storage() -> FakeStorage:
    return FakeStorage()


@pytest.fixture
def geo() -> FakeGeo:
    return FakeGeo()


@pytest.fixture
def mailbox() -> FakeMailbox:
    return FakeMailbox()


@pytest.fixture
def pushbox() -> FakePush:
    return FakePush()


@pytest.fixture
def client(db, fake_auth, storage, mailbox, pushbox, geo, monkeypatch) -> TestClient:
    fake_jwks = SimpleNamespace(
        get_signing_key_from_jwt=lambda _token: SimpleNamespace(key=SIGNING_KEY.public_key())
    )
    monkeypatch.setattr(auth, "_jwks_client", lambda: fake_jwks)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_supabase_admin] = lambda: fake_auth
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_email_sender] = lambda: mailbox
    app.dependency_overrides[get_push_sender] = lambda: pushbox
    app.dependency_overrides[get_geo_client] = lambda: geo
    app.dependency_overrides[get_optional_storage] = lambda: storage
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def admin(db) -> Profile:
    return add_profile(db, "Admin", role="admin")


@pytest.fixture
def member(db) -> Profile:
    return add_profile(db, "Maria", emergency_contact_phone="[Telèfon]")


@pytest.fixture(autouse=True)
def frozen_today(monkeypatch) -> date:
    """The tests' "today": events before it are past."""
    monkeypatch.setattr(clock, "today", lambda: date(2026, 12, 14))
    return date(2026, 12, 14)
