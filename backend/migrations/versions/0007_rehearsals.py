"""Create rehearsals, signups, music flags and reminder log

Revision ID: 0007
Revises: 0006
"""
import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"

TABLES = ("rehearsals", "rehearsal_signups", "music_member_flags", "rehearsal_reminders")


def upgrade() -> None:
    op.create_table(
        "rehearsals",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("rehearsal_date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("location", sa.String(), nullable=False, server_default=""),
        sa.Column("validated_at", sa.DateTime(timezone=True)),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("profiles.id")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index("ix_rehearsals_rehearsal_date", "rehearsals", ["rehearsal_date"])
    op.create_table(
        "rehearsal_signups",
        sa.Column("rehearsal_id", sa.Uuid(), sa.ForeignKey("rehearsals.id", ondelete="CASCADE"),
                  primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("profiles.id"), primary_key=True),
        sa.Column("attended", sa.Boolean()),
        sa.Column("walk_in", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_table(
        "music_member_flags",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("profiles.id"), primary_key=True),
        sa.Column("good_level", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "rehearsal_reminders",
        sa.Column("rehearsal_id", sa.Uuid(), sa.ForeignKey("rehearsals.id", ondelete="CASCADE"),
                  primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("profiles.id"), primary_key=True),
        sa.Column(
            "sent_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    for table in reversed(TABLES):
        op.drop_table(table)
