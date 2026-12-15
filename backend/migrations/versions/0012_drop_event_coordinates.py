"""Drop the map coordinates of events

Revision ID: 0012
Revises: 0011
"""
import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"


def upgrade() -> None:
    op.drop_column("events", "latitude")
    op.drop_column("events", "longitude")


def downgrade() -> None:
    op.add_column("events", sa.Column("latitude", sa.Float()))
    op.add_column("events", sa.Column("longitude", sa.Float()))
