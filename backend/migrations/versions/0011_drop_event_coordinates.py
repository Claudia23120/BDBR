"""Drop the map coordinates of events

Revision ID: 0011
Revises: 0010
"""
import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"


def upgrade() -> None:
    op.drop_column("events", "latitude")
    op.drop_column("events", "longitude")


def downgrade() -> None:
    op.add_column("events", sa.Column("latitude", sa.Float()))
    op.add_column("events", sa.Column("longitude", sa.Float()))
