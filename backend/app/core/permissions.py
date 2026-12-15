from typing import Annotated

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.db import get_db
from app.models import Profile
from app.services.groups import is_director


def require_music_director(
    user: CurrentUser, db: Annotated[Session, Depends(get_db)]
) -> Profile:
    """Only the (up to 4) music directors. A plain admin is deliberately not enough."""
    if not is_director(db, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Music directors only")
    return user


MusicDirector = Annotated[Profile, Depends(require_music_director)]
