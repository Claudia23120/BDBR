"""Separate push preferences from email ones

Revision ID: 0011
Revises: 0010
"""
import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"

PREFERENCES = ("push_bolos", "push_meetings", "push_rehearsals")


def upgrade() -> None:
    for name in PREFERENCES:
        op.add_column(
            "profiles",
            sa.Column(name, sa.Boolean(), nullable=False, server_default=sa.true()),
        )
    # A reminder row used to mean "emailed". Now each channel is tracked on its own.
    op.add_column(
        "rehearsal_reminders",
        sa.Column("email_sent", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "rehearsal_reminders",
        sa.Column("push_sent", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("rehearsal_reminders", "push_sent")
    op.drop_column("rehearsal_reminders", "email_sent")
    for name in PREFERENCES:
        op.drop_column("profiles", name)
