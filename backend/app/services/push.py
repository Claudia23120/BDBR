"""Web Push: the browser-side twin of the email sender. Same shape, same rules."""

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import urlsplit

from pywebpush import WebPushException, webpush
from sqlalchemy import delete, select

from app.core.settings import get_settings
from app.db import get_session_factory
from app.models import PushSubscription

logger = logging.getLogger(__name__)

_TTL_SECONDS = 24 * 3600  # a notification that waits more than a day for a phone is stale
_TIMEOUT_SECONDS = 10
_WORKERS = 8
# The browser tells us where to POST, so only the real push services are accepted (no SSRF)
ALLOWED_HOST_SUFFIXES = (
    ".googleapis.com",  # Chrome, Edge, Android
    ".mozilla.com",  # Firefox
    ".push.apple.com",  # Safari, iOS home-screen apps
    ".notify.windows.com",
)


def is_allowed_endpoint(endpoint: str) -> bool:
    parts = urlsplit(endpoint)
    host = parts.hostname or ""
    return parts.scheme == "https" and any(host.endswith(s) for s in ALLOWED_HOST_SUFFIXES)


@dataclass(frozen=True)
class PushMessage:
    """One notification for one member (it reaches every device they signed in on)."""

    user_id: object
    title: str
    body: str
    url: str  # path inside the app, opened when the notification is tapped


class PushSender(Protocol):
    def send(self, messages: list[PushMessage]) -> None: ...


class NullPushSender:
    """Used when VAPID keys aren't configured: the app keeps working, nothing is sent."""

    def send(self, messages: list[PushMessage]) -> None:
        if messages:
            logger.info("Push is not configured: %d notification(s) not sent", len(messages))


class WebPushSender:
    def __init__(self) -> None:
        settings = get_settings()
        self._key = settings.vapid_private_key
        self._subject = settings.vapid_subject

    def _push(self, sub: PushSubscription, message: PushMessage) -> bool:
        """False only when the device is gone for good (so its subscription can be deleted)."""
        try:
            webpush(
                {"endpoint": sub.endpoint, "keys": {"p256dh": sub.p256dh, "auth": sub.auth}},
                data=json.dumps({"title": message.title, "body": message.body, "url": message.url}),
                vapid_private_key=self._key,
                vapid_claims={"sub": self._subject},
                ttl=_TTL_SECONDS,
                timeout=_TIMEOUT_SECONDS,
            )
        except WebPushException as exc:
            status_code = getattr(exc.response, "status_code", None)
            if status_code in (404, 410):
                return False
            logger.error("Push to a device of %s failed (%s)", sub.user_id, status_code)
        except Exception:
            logger.exception("Push to a device of %s failed", sub.user_id)
        return True

    def send(self, messages: list[PushMessage]) -> None:
        """Runs after the response: it must never raise into the request that scheduled it."""
        if not messages:
            return
        try:
            with get_session_factory()() as db:
                ids = {m.user_id for m in messages}
                subs = list(
                    db.scalars(select(PushSubscription).where(PushSubscription.user_id.in_(ids)))
                )
                tasks = [(s, m) for m in messages for s in subs if s.user_id == m.user_id]
                with ThreadPoolExecutor(max_workers=_WORKERS) as pool:
                    results = list(pool.map(lambda t: self._push(*t), tasks))
                dead = {s.id for (s, _m), alive in zip(tasks, results, strict=True) if not alive}
                if dead:
                    db.execute(delete(PushSubscription).where(PushSubscription.id.in_(dead)))
                    db.commit()
        except Exception:
            logger.exception("Sending push notifications failed")


def get_push_sender() -> PushSender:
    return WebPushSender() if get_settings().push_configured else NullPushSender()
