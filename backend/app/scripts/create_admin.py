"""Create or promote the first admin.

Usage: python -m app.scripts.create_admin EMAIL "First name" "Last name"

If the email has no Supabase account yet, an invitation is sent. If it already
has one (e.g. created from the Supabase dashboard), it is just given a profile.
"""
import sys

from sqlalchemy import select

from app.db import get_db
from app.models import Profile
from app.services.supabase_admin import SupabaseAdmin


def main() -> None:
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    email, first_name, last_name = sys.argv[1].lower(), sys.argv[2], sys.argv[3]
    auth = SupabaseAdmin()
    db = next(get_db())

    profile = db.scalar(select(Profile).where(Profile.email == email))
    if profile:
        profile.role, profile.is_active = "admin", True
        action = "promoted"
    else:
        user_id = auth.find_user_id(email)
        action = "profile created for existing account"
        if user_id is None:
            user_id = auth.invite(email)
            action = "invited"
        db.add(
            Profile(
                id=user_id, email=email, first_name=first_name, last_name=last_name, role="admin"
            )
        )
    db.commit()
    print(f"{email}: {action} as admin")


if __name__ == "__main__":
    main()
