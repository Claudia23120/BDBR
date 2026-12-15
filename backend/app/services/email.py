import logging
import time
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.settings import get_settings

logger = logging.getLogger(__name__)

_BATCH_SIZE = 100  # Resend's limit per batch call
_PAUSE_BETWEEN_BATCHES = 0.6  # Resend allows 2 requests per second


@dataclass(frozen=True)
class Message:
    """One email for one recipient: nobody ever sees anybody else's address."""

    to: str
    subject: str
    html: str


class EmailSender(Protocol):
    def send(self, messages: list[Message]) -> None: ...


class NullSender:
    """Used when Resend isn't configured: the app keeps working, nothing is sent."""

    def send(self, messages: list[Message]) -> None:
        if messages:
            logger.warning("Email is not configured: %d message(s) not sent", len(messages))


class ResendSender:
    def __init__(self) -> None:
        settings = get_settings()
        self._from = settings.email_from
        self._headers = {"Authorization": f"Bearer {settings.resend_api_key}"}

    def send(self, messages: list[Message]) -> None:
        """Runs in a background task: it must never raise into the request that scheduled it."""
        for start in range(0, len(messages), _BATCH_SIZE):
            if start:
                time.sleep(_PAUSE_BETWEEN_BATCHES)
            chunk = messages[start : start + _BATCH_SIZE]
            payload = [
                {"from": self._from, "to": [m.to], "subject": m.subject, "html": m.html}
                for m in chunk
            ]
            try:
                response = httpx.post(
                    "https://api.resend.com/emails/batch",
                    headers=self._headers,
                    json=payload,
                    timeout=30,
                )
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                # Resend explains itself in the body ("Domain not verified", ...)
                logger.error(
                    "Resend rejected a batch of %d (%d): %s",
                    len(chunk),
                    exc.response.status_code,
                    exc.response.text[:300],
                )
            except httpx.HTTPError as exc:
                logger.error("Resend batch of %d failed: %s", len(chunk), exc)


def get_email_sender() -> EmailSender:
    return ResendSender() if get_settings().email_configured else NullSender()
