from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.core.settings import get_settings
from app.db import get_db
from app.models import PushSubscription
from app.schemas.push import PushConfig, PushSubscribe, PushUnsubscribe
from app.services.push import is_allowed_endpoint

router = APIRouter(prefix="/push", tags=["push"])
Db = Annotated[Session, Depends(get_db)]


@router.get("/config", response_model=PushConfig)
def push_config(_user: CurrentUser):
    return PushConfig(public_key=get_settings().vapid_public_key)


@router.put("/subscription", status_code=status.HTTP_204_NO_CONTENT)
def subscribe(body: PushSubscribe, user: CurrentUser, db: Db):
    """Register this device. Re-registering is harmless; a device that changes hands follows
    whoever signed in last."""
    if not get_settings().push_configured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "push_not_configured")
    if not is_allowed_endpoint(body.endpoint):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unknown push service")
    sub = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == body.endpoint))
    if sub is None:
        sub = PushSubscription(endpoint=body.endpoint)
        db.add(sub)
    sub.user_id = user.id
    sub.p256dh = body.keys.p256dh
    sub.auth = body.keys.auth
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/subscription", status_code=status.HTTP_204_NO_CONTENT)
def unsubscribe(body: PushUnsubscribe, user: CurrentUser, db: Db):
    sub = db.scalar(
        select(PushSubscription).where(
            PushSubscription.endpoint == body.endpoint, PushSubscription.user_id == user.id
        )
    )
    if sub is not None:
        db.delete(sub)
        db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
