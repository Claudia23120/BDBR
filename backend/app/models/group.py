import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

VISIBILITIES = ("open", "private")


class Group(Base):
    """A working group (Música today). Membership is managed by the junta only."""

    __tablename__ = "groups"
    __table_args__ = (
        CheckConstraint("visibility in ('open','private')", name="ck_groups_visibility"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String, unique=True)
    name: Mapped[str] = mapped_column(String)
    description: Mapped[str] = mapped_column(Text, default="")
    # "open": every member sees it; "private": only its members and the junta
    visibility: Mapped[str] = mapped_column(String, default="open", server_default="open")
    # Only Música has directors (they create rehearsals and validate attendance)
    has_directors: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    members: Mapped[list["GroupMember"]] = relationship(
        cascade="all, delete-orphan", back_populates="group"
    )


class GroupMember(Base):
    __tablename__ = "group_members"

    group_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("groups.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("profiles.id"), primary_key=True)
    is_director: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    group: Mapped[Group] = relationship(back_populates="members")
    user: Mapped["Profile"] = relationship()  # noqa: F821
