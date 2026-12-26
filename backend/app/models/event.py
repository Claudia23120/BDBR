import uuid
from datetime import UTC, date, datetime, time

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    Time,
    Uuid,
    false,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

EVENT_KINDS = ("bolo", "meeting")
EVENT_STATUSES = ("open", "cancelled")


class Event(Base):
    """A bolo or a meeting. They share everything except a few optional fields."""

    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("kind in ('bolo','meeting')", name="ck_events_kind"),
        CheckConstraint("status in ('open','cancelled')", name="ck_events_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    kind: Mapped[str] = mapped_column(String)
    title: Mapped[str] = mapped_column(String)
    description: Mapped[str] = mapped_column(Text, default="")
    location: Mapped[str] = mapped_column(String, default="")
    event_date: Mapped[date] = mapped_column(Date)
    # Bolo: "convocatòria" from / until. Meeting: start / end time.
    start_time: Mapped[time | None] = mapped_column(Time)
    end_time: Mapped[time | None] = mapped_column(Time)
    meeting_point: Mapped[str | None] = mapped_column(String)  # bolos only
    agenda: Mapped[str | None] = mapped_column(Text)  # meetings only, one point per line
    status: Mapped[str] = mapped_column(String, default="open", server_default="open")
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("profiles.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    attendees: Mapped[list["EventAttendee"]] = relationship(
        cascade="all, delete-orphan", back_populates="event"
    )
    responsibles: Mapped[list["EventResponsible"]] = relationship(
        cascade="all, delete-orphan", back_populates="event"
    )
    files: Mapped[list["EventFile"]] = relationship(
        cascade="all, delete-orphan",
        order_by="EventFile.created_at.desc()",
        back_populates="event",
    )
    schedule: Mapped[list["EventScheduleItem"]] = relationship(
        cascade="all, delete-orphan",
        order_by="EventScheduleItem.position",
        back_populates="event",
    )
    comments: Mapped[list["EventComment"]] = relationship(
        cascade="all, delete-orphan", order_by="EventComment.created_at"
    )
    route: Mapped["EventRoute | None"] = relationship(  # noqa: F821
        cascade="all, delete-orphan", uselist=False
    )


class EventAttendee(Base):
    """Signed-up member. No capacity limit and no validation step."""

    __tablename__ = "event_attendees"

    event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("events.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("profiles.id"), primary_key=True)
    # Options chosen when signing up: "Porto cotxe" and "Vull fer ball parlat"
    brings_car: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    wants_spoken_dance: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false()
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    event: Mapped[Event] = relationship(back_populates="attendees")
    user: Mapped["Profile"] = relationship()  # noqa: F821


class EventResponsible(Base):
    __tablename__ = "event_responsibles"

    event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("events.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("profiles.id"), primary_key=True)

    event: Mapped[Event] = relationship(back_populates="responsibles")
    user: Mapped["Profile"] = relationship()  # noqa: F821


class EventScheduleItem(Base):
    """One line of a bolo's timeline ("19:30 Convocatòria…")."""

    __tablename__ = "event_schedule_items"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("events.id", ondelete="CASCADE")
    )
    position: Mapped[int] = mapped_column(Integer, default=0)
    time: Mapped[time] = mapped_column(Time)
    text: Mapped[str] = mapped_column(String)

    event: Mapped[Event] = relationship(back_populates="schedule")


class EventFile(Base):
    """A document attached to an event. Bytes live in R2; this row is the metadata."""

    __tablename__ = "event_files"
    __table_args__ = (
        CheckConstraint("status in ('pending','ready')", name="ck_event_files_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("events.id", ondelete="CASCADE"))
    filename: Mapped[str] = mapped_column(String)
    storage_key: Mapped[str] = mapped_column(String, unique=True)
    content_type: Mapped[str] = mapped_column(String)
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    # "pending" until the browser has uploaded and the backend has verified the object
    status: Mapped[str] = mapped_column(String, default="pending", server_default="pending")
    uploaded_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("profiles.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    event: Mapped[Event] = relationship(back_populates="files")
    uploader: Mapped["Profile | None"] = relationship()  # noqa: F821


class EventComment(Base):
    """A note any member leaves on a bolo or meeting."""

    __tablename__ = "event_comments"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("events.id", ondelete="CASCADE"))
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("profiles.id"))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )

    user: Mapped["Profile"] = relationship()  # noqa: F821
