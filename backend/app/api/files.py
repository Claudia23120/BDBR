import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import AdminUser, CurrentUser
from app.core.settings import get_settings
from app.db import get_db
from app.models import Event, EventFile
from app.schemas.events import (
    FileDownloadOut,
    FileOut,
    FilePresignOut,
    FilePresignRequest,
    FileRulesOut,
)
from app.services.file_rules import (
    MIME_BY_EXTENSION,
    extension_of,
    sanitize_filename,
    signature_matches,
)
from app.services.storage import Storage, get_storage, new_key

router = APIRouter(tags=["files"])
Db = Annotated[Session, Depends(get_db)]
Store = Annotated[Storage, Depends(get_storage)]


def allowed_extensions() -> list[str]:
    """Extensions from the environment that we also know how to validate."""
    return [e for e in get_settings().upload_extensions if e in MIME_BY_EXTENSION]


@router.get("/files/rules", response_model=FileRulesOut)
def file_rules(_user: CurrentUser):
    return FileRulesOut(
        max_size_mb=get_settings().upload_max_size_mb, extensions=allowed_extensions()
    )


def _get_file(db: Session, event_id: uuid.UUID, file_id: uuid.UUID) -> EventFile:
    file = db.get(EventFile, file_id)
    if file is None or file.event_id != event_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found")
    return file


@router.post(
    "/events/{event_id}/files/presign",
    response_model=FilePresignOut,
    status_code=status.HTTP_201_CREATED,
)
def presign_upload(
    event_id: uuid.UUID, body: FilePresignRequest, admin: AdminUser, db: Db, storage: Store
):
    if db.get(Event, event_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")

    filename = sanitize_filename(body.filename)
    extension = extension_of(filename)
    if extension not in allowed_extensions():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "File type not allowed")
    if body.content_type.lower() not in MIME_BY_EXTENSION[extension]:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "File type does not match")
    if body.size > get_settings().upload_max_bytes:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "File too large")

    file_id = uuid.uuid4()
    content_type = body.content_type.lower()
    file = EventFile(
        id=file_id,
        event_id=event_id,
        filename=filename,
        storage_key=new_key(event_id, file_id),
        content_type=content_type,
        size_bytes=body.size,
        uploaded_by=admin.id,
    )
    db.add(file)
    db.commit()
    return FilePresignOut(
        file_id=file_id,
        upload_url=storage.presign_put(file.storage_key, content_type, body.size),
        headers={"Content-Type": content_type},
    )


def _reject(db: Session, storage: Storage, file: EventFile, reason: str) -> HTTPException:
    """Drop a bad upload (object and row) and build the error to return."""
    try:
        storage.delete(file.storage_key)
    finally:
        db.delete(file)
        db.commit()
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, reason)


@router.post("/events/{event_id}/files/{file_id}/confirm", response_model=FileOut)
def confirm_upload(
    event_id: uuid.UUID, file_id: uuid.UUID, _admin: AdminUser, db: Db, storage: Store
):
    file = _get_file(db, event_id, file_id)
    if file.status == "pending":
        stored = storage.stat(file.storage_key)
        if stored is None:
            raise HTTPException(status.HTTP_409_CONFLICT, "Upload not found")
        # Presigned URLs cannot cap size on their own, so verify what actually arrived.
        if stored.size != file.size_bytes or stored.size > get_settings().upload_max_bytes:
            raise _reject(db, storage, file, "File size does not match")
        if not signature_matches(extension_of(file.filename), storage.read_head(file.storage_key)):
            raise _reject(db, storage, file, "File content does not match its type")
        file.status = "ready"
        db.commit()
    return _file_out(file)


def _file_out(file: EventFile) -> FileOut:
    return FileOut(
        id=file.id,
        filename=file.filename,
        size_bytes=file.size_bytes,
        content_type=file.content_type,
        uploaded_by_name=file.uploader.full_name if file.uploader else None,
        created_at=file.created_at,
    )


@router.get("/events/{event_id}/files/{file_id}/download", response_model=FileDownloadOut)
def download_url(
    event_id: uuid.UUID, file_id: uuid.UUID, _user: CurrentUser, db: Db, storage: Store
):
    file = _get_file(db, event_id, file_id)
    if file.status != "ready":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found")
    return FileDownloadOut(url=storage.presign_get(file.storage_key, file.filename))


@router.delete("/events/{event_id}/files/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_file(event_id: uuid.UUID, file_id: uuid.UUID, _admin: AdminUser, db: Db, storage: Store):
    file = _get_file(db, event_id, file_id)
    storage.delete(file.storage_key)
    db.delete(file)
    db.commit()


