import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import CurrentUser
from app.db import get_db
from app.models import Event, EventComment
from app.schemas.events import CommentCreate, CommentOut

router = APIRouter(tags=["comments"])
Db = Annotated[Session, Depends(get_db)]


def _out(comment: EventComment, me: uuid.UUID, is_admin: bool) -> CommentOut:
    return CommentOut(
        id=comment.id,
        user_id=comment.user_id,
        first_name=comment.user.first_name,
        last_name=comment.user.last_name,
        body=comment.body,
        created_at=comment.created_at,
        can_delete=is_admin or comment.user_id == me,
    )


def _ensure_event(db: Session, event_id: uuid.UUID) -> None:
    if db.get(Event, event_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")


@router.get("/events/{event_id}/comments", response_model=list[CommentOut])
def list_comments(event_id: uuid.UUID, user: CurrentUser, db: Db):
    _ensure_event(db, event_id)
    rows = db.scalars(
        select(EventComment)
        .where(EventComment.event_id == event_id)
        .order_by(EventComment.created_at, EventComment.id)
    )
    return [_out(c, user.id, (user.role == "admin")) for c in rows]


@router.post(
    "/events/{event_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED
)
def add_comment(event_id: uuid.UUID, body: CommentCreate, user: CurrentUser, db: Db):
    _ensure_event(db, event_id)
    comment = EventComment(event_id=event_id, user_id=user.id, body=body.body)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return _out(comment, user.id, (user.role == "admin"))


@router.delete("/events/{event_id}/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(event_id: uuid.UUID, comment_id: uuid.UUID, user: CurrentUser, db: Db):
    comment = db.get(EventComment, comment_id)
    if comment is None or comment.event_id != event_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Comment not found")
    if not ((user.role == "admin") or comment.user_id == user.id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not your comment")
    db.delete(comment)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
