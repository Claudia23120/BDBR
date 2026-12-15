"""Create groups and group members, and the Música group

Revision ID: 0006
Revises: 0005
"""
import uuid

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    groups = op.create_table(
        "groups",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("slug", sa.String(), nullable=False, unique=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("visibility", sa.String(), nullable=False, server_default="open"),
        sa.Column("has_directors", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.CheckConstraint("visibility in ('open','private')", name="ck_groups_visibility"),
    )
    op.create_table(
        "group_members",
        sa.Column("group_id", sa.Uuid(), sa.ForeignKey("groups.id", ondelete="CASCADE"),
                  primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("profiles.id"), primary_key=True),
        sa.Column("is_director", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.execute("ALTER TABLE groups ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE group_members ENABLE ROW LEVEL SECURITY")
    # The only group that exists from day one
    op.bulk_insert(
        groups,
        [
            {
                "id": uuid.uuid4(),
                "slug": "musica",
                "name": "Música",
                "description": "Assajos i direcció musical de la colla.",
                "visibility": "open",
                "has_directors": True,
            }
        ],
    )


def downgrade() -> None:
    op.drop_table("group_members")
    op.drop_table("groups")
