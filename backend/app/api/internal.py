import hmac
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core import clock
from app.core.settings import get_settings
from app.db import get_db
from app.services.email import EmailSender, get_email_sender
from app.services.push import PushSender, get_push_sender
from app.services.reminders import send_rehearsal_reminders

router = APIRouter(prefix="/internal", tags=["internal"])


def require_cron_secret(authorization: Annotated[str | None, Header()] = None) -> None:
    """Only the scheduler holds CRON_SECRET. With no secret configured the route is closed."""
    secret = get_settings().cron_secret
    if not secret or not hmac.compare_digest(authorization or "", f"Bearer {secret}"):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Unauthorized")


@router.get("/reminders", dependencies=[Depends(require_cron_secret)])
def rehearsal_reminders(
    db: Annotated[Session, Depends(get_db)],
    sender: Annotated[EmailSender, Depends(get_email_sender)],
    push: Annotated[PushSender, Depends(get_push_sender)],
):
    """Vercel Cron calls this daily. Safe to call twice: nobody is emailed twice."""
    return {"sent": send_rehearsal_reminders(db, sender, clock.today(), push)}
