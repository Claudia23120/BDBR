"""Sign-up options: bringing a car and wanting to dance ball parlat

Revision ID: 0013
Revises: 0012
"""
import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"


def upgrade() -> None:
    for column in ("brings_car", "wants_spoken_dance"):
        op.add_column(
            "event_attendees",
            sa.Column(column, sa.Boolean(), nullable=False, server_default=sa.false()),
        )


def downgrade() -> None:
    op.drop_column("event_attendees", "wants_spoken_dance")
    op.drop_column("event_attendees", "brings_car")
