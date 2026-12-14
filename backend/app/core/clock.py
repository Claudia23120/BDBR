from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.core.settings import APP_TIMEZONE


def today() -> date:
    """Today's date in the colla's timezone (a single place so tests can patch it)."""
    return datetime.now(ZoneInfo(APP_TIMEZONE)).date()
