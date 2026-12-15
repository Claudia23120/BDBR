"""The rules of the music rehearsals. Pure queries and decisions, no HTTP here."""

import uuid
from dataclasses import dataclass
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Group, GroupMember, MusicMemberFlag, Profile, Rehearsal, RehearsalSignup
from app.services.groups import MUSIC_SLUG

SEATS_GENERAL = 3
SEATS_RESERVED = 3
SEATS_SUPPORTER = 1
SEATS_TITULAR = SEATS_GENERAL + SEATS_RESERVED
SEATS_DIRECTOR = 1
SEATS_TOTAL = SEATS_TITULAR + SEATS_SUPPORTER + SEATS_DIRECTOR
MIN_REHEARSALS_PER_YEAR = 3


def attendance_counts(db: Session, year: int) -> dict[uuid.UUID, int]:
    """Validated rehearsals each member attended in a calendar year."""
    rows = db.execute(
        select(RehearsalSignup.user_id, func.count())
        .join(Rehearsal, Rehearsal.id == RehearsalSignup.rehearsal_id)
        .where(
            RehearsalSignup.attended.is_(True),
            Rehearsal.validated_at.is_not(None),
            Rehearsal.rehearsal_date >= date(year, 1, 1),
            Rehearsal.rehearsal_date <= date(year, 12, 31),
        )
        .group_by(RehearsalSignup.user_id)
    ).all()
    return {user_id: count for user_id, count in rows}


def good_level_ids(db: Session) -> set[uuid.UUID]:
    return set(db.scalars(select(MusicMemberFlag.user_id).where(MusicMemberFlag.good_level)))


def director_ids(db: Session) -> set[uuid.UUID]:
    """Music directors: the first one signed up to a day takes the extra director seat."""
    return set(
        db.scalars(
            select(GroupMember.user_id)
            .join(Group, Group.id == GroupMember.group_id)
            .where(
                Group.slug == MUSIC_SLUG,
                Group.has_directors.is_(True),
                GroupMember.is_director.is_(True),
            )
        )
    )


def has_priority(
    profile: Profile, counts: dict[uuid.UUID, int], good: set[uuid.UUID]
) -> bool:
    """Titulars below the yearly minimum, or without "bon nivell", get priority seats.

    Supporters never have priority: their single seat goes to whoever signs up first.
    """
    if profile.member_type != "titular":
        return False
    return counts.get(profile.id, 0) < MIN_REHEARSALS_PER_YEAR or profile.id not in good


@dataclass
class Occupancy:
    priority: int  # titulars with priority
    general: int  # titulars without priority
    supporters: int
    director: int = 0  # 1 when a music director holds the extra seat

    @property
    def titulars(self) -> int:
        return self.priority + self.general

    @property
    def total(self) -> int:
        return self.titulars + self.supporters + self.director

    # How the 7 diamonds are filled: priority people take the reserved seats first
    @property
    def reserved_filled(self) -> int:
        return min(self.priority, SEATS_RESERVED)

    @property
    def general_filled(self) -> int:
        return min(self.general + max(0, self.priority - SEATS_RESERVED), SEATS_GENERAL)

    @property
    def supporter_filled(self) -> int:
        return min(self.supporters, SEATS_SUPPORTER)


def signed_up_profiles(db: Session, rehearsal: Rehearsal) -> list[Profile]:
    """Active members signed up, in sign-up order. A deactivated member frees their seat."""
    return list(
        db.scalars(
            select(Profile)
            .join(RehearsalSignup, RehearsalSignup.user_id == Profile.id)
            .where(RehearsalSignup.rehearsal_id == rehearsal.id, Profile.is_active.is_(True))
            .order_by(RehearsalSignup.created_at, Profile.first_name)
        )
    )


def occupancy(
    profiles: list[Profile],
    counts: dict[uuid.UUID, int],
    good: set[uuid.UUID],
    directors: set[uuid.UUID] = frozenset(),
) -> Occupancy:
    priority = general = supporters = director = 0
    for profile in profiles:
        if profile.id in directors and director < SEATS_DIRECTOR:
            director += 1  # the first director signed up sits in the extra seat
        elif profile.member_type == "supporter":
            supporters += 1
        elif has_priority(profile, counts, good):
            priority += 1
        else:
            general += 1
    return Occupancy(priority, general, supporters, director)


def seat_state(
    person: Profile, occ: Occupancy, person_has_priority: bool, is_director: bool = False
) -> str:
    """'open' | 'priority_only' | 'full' for someone who is not signed up yet.

    * director: the extra director seat when it is free, otherwise the rules below
    * titular: needs a free titular seat; without priority, also one of the 3 general ones
    * supporter: needs the single supporter seat
    """
    if is_director and occ.director < SEATS_DIRECTOR:
        return "open"
    if person.member_type == "supporter":
        return "full" if occ.supporters >= SEATS_SUPPORTER else "open"
    if occ.titulars >= SEATS_TITULAR:
        return "full"
    if not person_has_priority and occ.general >= SEATS_GENERAL:
        return "priority_only"
    return "open"
