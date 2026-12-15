import uuid
from datetime import date, datetime, time

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String, Time, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Rehearsal(Base):
    """A music rehearsal day. Seats: 3 general + 3 reserved for priority + 1 supporter."""

    __tablename__ = "rehearsals"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    rehearsal_date: Mapped[date] = mapped_column(Date, index=True)
    start_time: Mapped[time] = mapped_column(Time)
    location: Mapped[str] = mapped_column(String, default="")
    # Set when the directors validate the attendance list; cleared by any later change
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Set when a director cancels the day: nobody can sign up and it never counts as attendance
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("profiles.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    signups: Mapped[list["RehearsalSignup"]] = relationship(
        cascade="all, delete-orphan", back_populates="rehearsal"
    )


class RehearsalSignup(Base):
    __tablename__ = "rehearsal_signups"

    rehearsal_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("rehearsals.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("profiles.id"), primary_key=True)
    # None = pending; the member can never set it, only a director at roll call
    attended: Mapped[bool | None] = mapped_column(Boolean)
    # Showed up without signing up: added by a director at roll call, ignores the seat limits
    walk_in: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    rehearsal: Mapped[Rehearsal] = relationship(back_populates="signups")
    user: Mapped["Profile"] = relationship()  # noqa: F821


class MusicMemberFlag(Base):
    """Private to the music directors: nobody else may ever see these."""

    __tablename__ = "music_member_flags"

    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("profiles.id"), primary_key=True)
    good_level: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")


class ReminderLog(Base):
    """Which rehearsal reminders were already sent, so a re-run never emails twice."""

    __tablename__ = "rehearsal_reminders"

    rehearsal_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("rehearsals.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("profiles.id"), primary_key=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Each channel is logged apart, so a push-only member is still reminded exactly once
    email_sent: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    push_sent: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
