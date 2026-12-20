import uuid
from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

EventKind = Literal["bolo", "meeting"]
EventStatus = Literal["open", "cancelled"]


class PersonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    first_name: str
    last_name: str


class AttendeeOut(PersonOut):
    member_type: Literal["titular", "supporter"]
    brings_car: bool = False
    wants_spoken_dance: bool = False


class AttendanceOptions(BaseModel):
    """What a member ticks when signing up. Both default to off."""

    model_config = ConfigDict(extra="forbid")

    brings_car: bool = False
    wants_spoken_dance: bool = False


class ScheduleItem(BaseModel):
    time: time
    text: str = Field(min_length=1, max_length=200)

    model_config = ConfigDict(from_attributes=True)


class FileOut(BaseModel):
    id: uuid.UUID
    filename: str
    size_bytes: int
    content_type: str
    uploaded_by_name: str | None
    created_at: datetime


class CommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    body: str = Field(min_length=1, max_length=2000)


class CommentOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    first_name: str
    last_name: str
    body: str
    created_at: datetime
    can_delete: bool


class EventSummary(BaseModel):
    id: uuid.UUID
    kind: EventKind
    title: str
    description: str
    location: str
    event_date: date
    start_time: time | None
    end_time: time | None
    status: EventStatus
    is_past: bool
    attendee_count: int
    me_attending: bool
    me_brings_car: bool = False
    me_wants_spoken_dance: bool = False


class EventDetail(EventSummary):
    meeting_point: str | None
    agenda: list[str]
    responsibles: list[PersonOut]
    schedule: list[ScheduleItem]
    attendees: list[AttendeeOut]
    files: list[FileOut]


class _EventFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    location: str = Field(default="", max_length=200)
    event_date: date
    start_time: time | None = None
    end_time: time | None = None
    meeting_point: str | None = Field(default=None, max_length=200)
    agenda: str | None = Field(default=None, max_length=5000)
    responsible_ids: list[uuid.UUID] = Field(default_factory=list, max_length=30)
    schedule: list[ScheduleItem] = Field(default_factory=list, max_length=40)


class EventCreate(_EventFields):
    kind: EventKind
    # Wired to the "avisar la colla per correu" switch; the emails arrive in phase 4.
    notify: bool = True


class EventUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    location: str | None = Field(default=None, max_length=200)
    event_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    meeting_point: str | None = Field(default=None, max_length=200)
    agenda: str | None = Field(default=None, max_length=5000)
    status: EventStatus | None = None
    responsible_ids: list[uuid.UUID] | None = Field(default=None, max_length=30)
    schedule: list[ScheduleItem] | None = Field(default=None, max_length=40)


class FilePresignRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    filename: str = Field(min_length=1, max_length=255)
    content_type: str = Field(min_length=1, max_length=100)
    size: int = Field(gt=0)


class FilePresignOut(BaseModel):
    file_id: uuid.UUID
    upload_url: str
    # Headers the browser must send with the PUT
    headers: dict[str, str]


class FileDownloadOut(BaseModel):
    url: str


class FileRulesOut(BaseModel):
    max_size_mb: int
    extensions: list[str]
