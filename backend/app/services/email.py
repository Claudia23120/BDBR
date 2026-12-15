import logging
import time
from dataclasses import dataclass
from typing import Protocol

import httpx
from fastapi import BackgroundTasks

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


def _mask(address: str) -> str:
    """'anna@example.org' -> 'a***@example.org': enough to recognise it, not to leak it."""
    local, _, domain = address.partition("@")
    return f"{local[:1]}***@{domain}"


class ResendSender:
    _BATCH_URL = "https://api.resend.com/emails/batch"
    _SINGLE_URL = "https://api.resend.com/emails"

    def __init__(self) -> None:
        settings = get_settings()
        self._from = settings.email_from
        self._headers = {"Authorization": f"Bearer {settings.resend_api_key}"}

    def _payload(self, message: Message) -> dict:
        return {
            "from": self._from,
            "to": [message.to],
            "subject": message.subject,
            "html": message.html,
        }

    def _post(self, url: str, body) -> httpx.Response:
        response = httpx.post(url, headers=self._headers, json=body, timeout=30)
        response.raise_for_status()
        return response

    def send(self, messages: list[Message]) -> None:
        """Runs in a background task: it must never raise into the request that scheduled it."""
        for start in range(0, len(messages), _BATCH_SIZE):
            if start:
                time.sleep(_PAUSE_BETWEEN_BATCHES)
            self._send_batch(messages[start : start + _BATCH_SIZE])

    def _send_batch(self, chunk: list[Message]) -> None:
        try:
            self._post(self._BATCH_URL, [self._payload(m) for m in chunk])
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            logger.error(
                "Resend rejected a batch of %d (%d): %s",
                len(chunk),
                status_code,
                exc.response.text[:300],
            )
            # A batch is all-or-nothing, so one bad address would silence everybody. A 422 means
            # the problem is in the data (not the account, domain or key): retry one by one so
            # the valid recipients still get their email.
            if status_code == 422 and len(chunk) > 1:
                self._send_one_by_one(chunk)
        except httpx.HTTPError as exc:
            logger.error("Resend batch of %d failed: %s", len(chunk), exc)

    def _send_one_by_one(self, chunk: list[Message]) -> None:
        for index, message in enumerate(chunk):
            if index:
                time.sleep(_PAUSE_BETWEEN_BATCHES)
            try:
                self._post(self._SINGLE_URL, self._payload(message))
            except httpx.HTTPStatusError as exc:
                logger.error(
                    "Resend rejected the email to %s (%d): %s",
                    _mask(message.to),
                    exc.response.status_code,
                    exc.response.text[:200],
                )
            except httpx.HTTPError as exc:
                logger.error("Sending to %s failed: %s", _mask(message.to), exc)


def get_email_sender() -> EmailSender:
    return ResendSender() if get_settings().email_configured else NullSender()


def deliver(background: BackgroundTasks, sender: EmailSender, messages: list[Message]) -> None:
    """Send after the response normally; inline on Vercel.

    Serverless functions can be frozen once the response is out, so work scheduled "after"
    it is not guaranteed to finish there. Sending takes about a second, which is fine.
    """
    if not messages:
        return
    if get_settings().on_vercel:
        sender.send(messages)
    else:
        background.add_task(sender.send, messages)
