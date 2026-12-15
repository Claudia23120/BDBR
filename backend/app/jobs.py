import logging
from contextlib import asynccontextmanager
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import FastAPI

from app.core import clock
from app.core.settings import APP_TIMEZONE, get_settings
from app.db import get_session_factory
from app.services.email import get_email_sender
from app.services.push import get_push_sender
from app.services.reminders import send_rehearsal_reminders

logger = logging.getLogger(__name__)

REMINDER_HOUR = 18  # local time: "tomorrow" reminders land the evening before


def run_reminders() -> None:
    try:
        with get_session_factory()() as db:
            sent = send_rehearsal_reminders(
                db, get_email_sender(), clock.today(), get_push_sender()
            )
        logger.info("Rehearsal reminders sent: %d", sent)
    except Exception:  # a failed run must never take the scheduler down
        logger.exception("Rehearsal reminders failed")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    scheduler = None
    if get_settings().scheduler_active:
        scheduler = BackgroundScheduler(timezone=ZoneInfo(APP_TIMEZONE))
        scheduler.add_job(
            run_reminders,
            CronTrigger(hour=REMINDER_HOUR, minute=0, timezone=ZoneInfo(APP_TIMEZONE)),
            id="rehearsal-reminders",
            replace_existing=True,
        )
        scheduler.start()
    try:
        yield
    finally:
        if scheduler:
            scheduler.shutdown(wait=False)
