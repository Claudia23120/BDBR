from datetime import date

import pytest
from fastapi import BackgroundTasks
from fastapi.testclient import TestClient
from sqlalchemy.pool import NullPool

from app.core.settings import get_settings
from app.db import engine_options, get_db
from app.main import create_app
from app.services.email import (
    Message,
    NullSender,  # noqa: F401  (documented default)
    deliver,
    get_email_sender,
)
from tests.helpers import FakeMailbox


@pytest.fixture
def on_vercel(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_locally_the_api_lives_at_the_root(client):
    assert client.get("/health").status_code == 200
    assert client.get("/api/health").status_code == 404


def test_on_vercel_the_api_lives_under_api(on_vercel, db):
    # Vercel gives the backend the full path ("/api/health"), not "/health"
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    api = TestClient(app)
    assert api.get("/api/health").json() == {"status": "ok"}
    assert api.get("/health").status_code == 404
    assert api.get("/api/me").status_code == 401  # real routes are there too


def test_the_prefix_can_be_set_explicitly(monkeypatch):
    monkeypatch.setenv("API_PREFIX", "/v1/")
    get_settings.cache_clear()
    try:
        assert get_settings().effective_api_prefix == "/v1"
        assert TestClient(create_app()).get("/v1/health").status_code == 200
    finally:
        get_settings.cache_clear()


def test_the_in_process_scheduler_is_off_on_vercel(on_vercel):
    settings = get_settings()
    assert settings.on_vercel and settings.scheduler_active is False


def test_serverless_connections_are_not_pooled(on_vercel):
    options = engine_options()
    assert options["poolclass"] is NullPool
    assert options["connect_args"] == {"prepare_threshold": None}  # transaction pooler


def test_locally_connections_are_pooled():
    assert engine_options() == {"pool_pre_ping": True}


def test_emails_go_out_inline_on_vercel_and_in_the_background_otherwise(monkeypatch):
    messages = [Message("a@example.org", "Hola", "<p>hola</p>")]

    mailbox, background = FakeMailbox(), BackgroundTasks()
    deliver(background, mailbox, messages)
    assert mailbox.sent == [] and len(background.tasks) == 1  # queued for after the response

    monkeypatch.setenv("VERCEL", "1")
    get_settings.cache_clear()
    try:
        inline_mailbox, inline_background = FakeMailbox(), BackgroundTasks()
        deliver(inline_background, inline_mailbox, messages)
        assert inline_mailbox.sent == messages and inline_background.tasks == []
    finally:
        get_settings.cache_clear()


# --- the cron endpoint ---------------------------------------------------------------------------


@pytest.fixture
def cron(client, mailbox, monkeypatch):
    monkeypatch.setenv("CRON_SECRET", "s3cret-value")
    get_settings.cache_clear()
    yield client
    get_settings.cache_clear()


def test_cron_is_closed_when_no_secret_is_configured(client):
    assert client.get("/internal/reminders").status_code == 401
    assert (
        client.get("/internal/reminders", headers={"Authorization": "Bearer "}).status_code == 401
    )


def test_cron_rejects_wrong_or_missing_secrets(cron):
    assert cron.get("/internal/reminders").status_code == 401
    assert (
        cron.get("/internal/reminders", headers={"Authorization": "Bearer nope"}).status_code == 401
    )
    assert (
        cron.get("/internal/reminders", headers={"Authorization": "s3cret-value"}).status_code
        == 401
    )


def test_cron_runs_the_reminders_with_the_right_secret(cron, db, mailbox, frozen_today):
    from tests.helpers import add_profile, add_rehearsal, sign

    day = add_rehearsal(db, date(2026, 12, 15))  # "tomorrow" in the frozen calendar
    sign(db, day, add_profile(db, "Anna"))
    ok = cron.get("/internal/reminders", headers={"Authorization": "Bearer s3cret-value"})
    assert ok.status_code == 200 and ok.json() == {"sent": 1}
    assert mailbox.to() == ["anna@example.org"]
    again = cron.get("/internal/reminders", headers={"Authorization": "Bearer s3cret-value"})
    assert again.json() == {"sent": 0}  # a repeated delivery of the cron call is harmless


def test_get_email_sender_is_still_the_null_sender_without_resend():
    assert isinstance(get_email_sender(), NullSender)
