"""Add dni and birth_date to profiles

Revision ID: 0004
Revises: 0003
"""
import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.add_column("profiles", sa.Column("dni", sa.String()))
    op.add_column("profiles", sa.Column("birth_date", sa.Date()))


def downgrade() -> None:
    op.drop_column("profiles", "birth_date")
    op.drop_column("profiles", "dni")
