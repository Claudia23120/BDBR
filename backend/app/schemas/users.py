import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core import clock
from app.services.dni import normalize_dni

MemberType = Literal["titular", "supporter"]
Role = Literal["normal", "admin"]


class _Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MemberOut(_Out):
    """What any logged-in member can see about another member. No contact data."""

    id: uuid.UUID
    first_name: str
    last_name: str
    member_type: MemberType
    position: str | None
    joined_at: date | None


class MeOut(_Out):
    id: uuid.UUID
    email: str
    first_name: str
    last_name: str
    phone: str | None
    dni: str | None
    birth_date: date | None
    show_birthday: bool
    member_type: MemberType
    role: Role
    position: str | None
    joined_at: date | None
    emergency_contact_name: str | None
    emergency_contact_phone: str | None
    notify_bolos: bool
    notify_meetings: bool
    notify_rehearsals: bool
    push_bolos: bool
    push_meetings: bool
    push_rehearsals: bool
    # Not a column: filled in by the endpoint from the Música group
    is_music_director: bool = False


class MeUpdate(BaseModel):
    """Fields a member may edit on their own profile."""

    model_config = ConfigDict(extra="forbid")

    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    phone: str | None = Field(default=None, max_length=30)
    dni: str | None = None
    birth_date: date | None = None
    show_birthday: bool | None = None
    joined_at: date | None = None
    emergency_contact_name: str | None = Field(default=None, max_length=100)
    emergency_contact_phone: str | None = Field(default=None, max_length=30)
    notify_bolos: bool | None = None
    notify_meetings: bool | None = None
    notify_rehearsals: bool | None = None
    push_bolos: bool | None = None
    push_meetings: bool | None = None
    push_rehearsals: bool | None = None


    @field_validator("dni")
    @classmethod
    def _valid_dni(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return normalize_dni(value)

    @field_validator("birth_date")
    @classmethod
    def _plausible_birth_date(cls, value: date | None) -> date | None:
        if value is not None and not (date(1900, 1, 1) <= value < clock.today()):
            raise ValueError("Implausible birth date")
        return value


class AdminUserOut(MeOut):
    is_active: bool


class UserInvite(BaseModel):
    email: EmailStr
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    member_type: MemberType = "titular"
    role: Role = "normal"
    joined_at: date | None = None


class AdminUserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    member_type: MemberType | None = None
    role: Role | None = None
    position: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None
