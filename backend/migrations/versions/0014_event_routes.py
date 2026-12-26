"""Walking routes of the bolos, their important points and the geo cache

Revision ID: 0014
Revises: 0013
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0014"
down_revision = "0013"

JSON = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")

# True for the members of the junta; SECURITY DEFINER because profiles has RLS and no policies,
# so a policy could not read it directly.
IS_ADMIN = """
CREATE OR REPLACE FUNCTION public.is_admin() RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public
AS $$
  SELECT EXISTS (
    SELECT 1 FROM public.profiles
    WHERE id = auth.uid() AND role = 'admin' AND is_active
  )
$$
"""


def upgrade() -> None:
    op.create_table(
        "event_routes",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("event_id", sa.Uuid(), sa.ForeignKey("events.id", ondelete="CASCADE"),
                  nullable=False, unique=True),
        sa.Column("city", sa.String(), nullable=False, server_default="Barcelona"),
        sa.Column("start", JSON, nullable=False),
        sa.Column("end", JSON, nullable=False),
        sa.Column("streets", JSON, nullable=False),
        sa.Column("waypoints", JSON, nullable=False),
        sa.Column("geojson", JSON, nullable=False),
        sa.Column("distance_m", sa.Float(), nullable=False, server_default="0"),
        sa.Column("updated_by", sa.Uuid(), sa.ForeignKey("profiles.id")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(),
                  nullable=False),
    )
    op.create_table(
        "event_route_points",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("route_id", sa.Uuid(), sa.ForeignKey("event_routes.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lng", sa.Float(), nullable=False),
        sa.Column("name", sa.String(), nullable=False, server_default=""),
        sa.CheckConstraint("kind in ('lluiment','carretillada')", name="ck_route_points_kind"),
    )
    op.create_table(
        "geo_cache",
        sa.Column("key", sa.String(), primary_key=True),
        sa.Column("value", JSON, nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )

    # The backend (table owner) is unaffected by RLS. These policies protect the tables when
    # they are reached through Supabase's own API: everybody signed in can read a route, only
    # the junta can change it. geo_cache gets no policy: nobody but the backend touches it.
    op.execute(IS_ADMIN)
    for table in ("event_routes", "event_route_points", "geo_cache"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    for table in ("event_routes", "event_route_points"):
        op.execute(
            f"CREATE POLICY {table}_read ON {table} FOR SELECT TO authenticated USING (true)"
        )
        op.execute(
            f"CREATE POLICY {table}_admin_write ON {table} FOR ALL TO authenticated "
            "USING (public.is_admin()) WITH CHECK (public.is_admin())"
        )


def downgrade() -> None:
    op.drop_table("geo_cache")
    op.drop_table("event_route_points")
    op.drop_table("event_routes")
    op.execute("DROP FUNCTION IF EXISTS public.is_admin()")
