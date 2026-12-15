import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Visibility = Literal["open", "private"]


class GroupSummary(BaseModel):
    id: uuid.UUID
    slug: str
    name: str
    description: str
    visibility: Visibility
    has_directors: bool
    member_count: int
    director_count: int


class GroupMemberOut(BaseModel):
    id: uuid.UUID
    first_name: str
    last_name: str
    member_type: Literal["titular", "supporter"]
    is_director: bool


class GroupDetail(GroupSummary):
    max_directors: int
    members: list[GroupMemberOut]


class GroupCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=500)
    visibility: Visibility = "private"


class GroupUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=500)
    visibility: Visibility | None = None


class DirectorUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_director: bool
