"""Create profiles table

Revision ID: 0001
Revises:
"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "profiles",
        sa.Column("id", sa.Uuid(), sa.ForeignKey("auth.users.id"), primary_key=True),
        sa.Column("email", sa.String(), nullable=False, unique=True),
        sa.Column("first_name", sa.String(), nullable=False, server_default=""),
        sa.Column("last_name", sa.String(), nullable=False, server_default=""),
        sa.Column("phone", sa.String()),
        sa.Column("member_type", sa.String(), nullable=False, server_default="titular"),
        sa.Column("role", sa.String(), nullable=False, server_default="normal"),
        sa.Column("position", sa.String()),
        sa.Column("joined_at", sa.Date()),
        sa.Column("emergency_contact_name", sa.String()),
        sa.Column("emergency_contact_phone", sa.String()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notify_bolos", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notify_meetings", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notify_rehearsals", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint(
            "member_type in ('titular','supporter')", name="ck_profiles_member_type"
        ),
        sa.CheckConstraint("role in ('normal','admin')", name="ck_profiles_role"),
    )
    # Second barrier: deny everything through Supabase's own API (PostgREST).
    # No policies are created, so anon/authenticated roles get no rows.
    # The backend connects as the table owner and is not affected.
    op.execute("ALTER TABLE profiles ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("profiles")
