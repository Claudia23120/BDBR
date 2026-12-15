import re
import unicodedata

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Group, GroupMember, Profile

MAX_DIRECTORS = 4
MUSIC_SLUG = "musica"


def slugify(name: str) -> str:
    """'Comunicació i Xarxes' -> 'comunicacio-i-xarxes' (always non-empty)."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-") or "grup"


def unique_slug(db: Session, name: str) -> str:
    base = slugify(name)
    slug, n = base, 2
    while db.scalar(select(Group.id).where(Group.slug == slug)):
        slug, n = f"{base}-{n}", n + 1
    return slug


def active_directors(db: Session, group: Group) -> int:
    """Directors who can still log in: a deactivated director frees their slot."""
    return db.scalar(
        select(func.count())
        .select_from(GroupMember)
        .join(Profile, Profile.id == GroupMember.user_id)
        .where(
            GroupMember.group_id == group.id,
            GroupMember.is_director.is_(True),
            Profile.is_active.is_(True),
        )
    )


def is_director(db: Session, user: Profile, slug: str = MUSIC_SLUG) -> bool:
    """Whether `user` is a director of the group `slug`. Used by Música (rehearsals)."""
    return bool(
        db.scalar(
            select(GroupMember.user_id)
            .join(Group, Group.id == GroupMember.group_id)
            .where(
                Group.slug == slug,
                GroupMember.user_id == user.id,
                GroupMember.is_director.is_(True),
                Group.has_directors.is_(True),
            )
        )
    )
