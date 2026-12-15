import uuid
from datetime import date, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MemberType = Literal["titular", "supporter"]
# What the requesting member can do about a day. Never says why (priority / good level).
SeatState = Literal["going", "open", "priority_only", "full", "closed", "cancelled"]
MyStatus = Literal["none", "going", "attended", "pending_validation", "absent"]


class Seats(BaseModel):
    general_filled: int
    reserved_filled: int
    supporter_filled: int
    director_filled: int


class RehearsalAttendee(BaseModel):
    id: uuid.UUID
    first_name: str
    last_name: str
    member_type: MemberType


class MyRehearsal(BaseModel):
    state: SeatState
    status: MyStatus


class RehearsalOut(BaseModel):
    id: uuid.UUID
    rehearsal_date: date
    start_time: time
    location: str
    is_past: bool
    validated: bool
    cancelled: bool
    count: int
    seats: Seats
    attendees: list[RehearsalAttendee]
    me: MyRehearsal


class RehearsalCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rehearsal_date: date
    start_time: time = time(20, 30)
    location: str = Field(default="", max_length=200)


class RehearsalUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rehearsal_date: date | None = None
    start_time: time | None = None
    location: str | None = Field(default=None, max_length=200)


class RollCallPerson(BaseModel):
    id: uuid.UUID
    first_name: str
    last_name: str
    member_type: MemberType
    priority: bool  # shown to directors only
    attended: bool | None
    walk_in: bool


class RollCallOut(BaseModel):
    rehearsal: RehearsalOut
    people: list[RollCallPerson]
    came: int
    absent: int
    pending: int


class AttendanceSet(BaseModel):
    model_config = ConfigDict(extra="forbid")

    attended: bool | None


class WalkIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: uuid.UUID


class AttendanceRow(BaseModel):
    """What the junta may see about anyone: how many validated rehearsals, nothing else."""

    id: uuid.UUID
    first_name: str
    last_name: str
    member_type: MemberType
    rehearsals_attended: int
    minimum: int
    below_minimum: bool


class DirectorMemberRow(AttendanceRow):
    """Directors only: adds the private "bon nivell" mark and the priority it implies."""

    good_level: bool
    has_priority: bool


class GoodLevelUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    good_level: bool


class MyStats(BaseModel):
    year: int
    rehearsals_attended: int
    rehearsals_minimum: int
    rehearsals_missing: int
    bolos_attended: int
    bolos_total: int
