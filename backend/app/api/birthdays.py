import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.db import get_db
from app.models import Profile
from app.services.birthdays import MAX_RANGE_DAYS, birthdays_between

router = APIRouter(tags=["birthdays"])


class BirthdayOut(BaseModel):
    """Deliberately minimal: who and which day. Never the birth year, age or contact data."""

    id: uuid.UUID
    first_name: str
    last_name: str
    date: date


def visible_birthdays(db: Session, date_from: date, date_to: date) -> list[tuple[Profile, date]]:
    profiles = list(
        db.scalars(
            select(Profile).where(
                Profile.is_active.is_(True),
                Profile.show_birthday.is_(True),
                Profile.birth_date.is_not(None),
            )
        )
    )
    return list(birthdays_between(profiles, date_from, date_to))


@router.get("/birthdays", response_model=list[BirthdayOut])
def list_birthdays(
    _user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    date_from: date,
    date_to: date,
):
    if date_to < date_from or (date_to - date_from).days > MAX_RANGE_DAYS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Invalid date range")
    return [
        BirthdayOut(id=p.id, first_name=p.first_name, last_name=p.last_name, date=day)
        for p, day in visible_birthdays(db, date_from, date_to)
    ]
