from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.db import get_db
from app.schemas.users import MeOut, MeUpdate

router = APIRouter(prefix="/me", tags=["me"])

# Columns that cannot be null: an explicit null from the client is ignored.
_NOT_NULLABLE = {
    "first_name",
    "last_name",
    "show_birthday",
    "notify_bolos",
    "notify_meetings",
    "notify_rehearsals",
}


@router.get("", response_model=MeOut)
def read_me(user: CurrentUser):
    return user


@router.patch("", response_model=MeOut)
def update_me(body: MeUpdate, user: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    for field, value in body.model_dump(exclude_unset=True).items():
        if value is None and field in _NOT_NULLABLE:
            continue
        setattr(user, field, value)
    db.add(user)
    db.commit()
    return user
