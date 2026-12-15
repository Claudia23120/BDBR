import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, String, Uuid, func, true
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

MEMBER_TYPES = ("titular", "supporter")
ROLES = ("normal", "admin")


class Profile(Base):
    """A member of the colla. `id` is the Supabase Auth user id."""

    __tablename__ = "profiles"
    __table_args__ = (
        CheckConstraint("member_type in ('titular','supporter')", name="ck_profiles_member_type"),
        CheckConstraint("role in ('normal','admin')", name="ck_profiles_role"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    email: Mapped[str] = mapped_column(String, unique=True)
    first_name: Mapped[str] = mapped_column(String, default="")
    last_name: Mapped[str] = mapped_column(String, default="")
    phone: Mapped[str | None] = mapped_column(String)
    dni: Mapped[str | None] = mapped_column(String)
    birth_date: Mapped[date | None] = mapped_column(Date)
    # Whether the day and month show up in the colla's calendar (the year never does)
    show_birthday: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    member_type: Mapped[str] = mapped_column(String, default="titular")
    role: Mapped[str] = mapped_column(String, default="normal")
    position: Mapped[str | None] = mapped_column(String)
    joined_at: Mapped[date | None] = mapped_column(Date)
    emergency_contact_name: Mapped[str | None] = mapped_column(String)
    emergency_contact_phone: Mapped[str | None] = mapped_column(String)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    notify_bolos: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    notify_meetings: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    notify_rehearsals: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    # Same three topics, but as a notification on the member's devices
    push_bolos: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    push_meetings: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    push_rehearsals: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()
