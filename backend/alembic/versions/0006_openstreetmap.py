"""Store the separable OpenStreetMap geographic layer and public search cache."""

import sqlalchemy as sa

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

OSM_IDENTITY = (
    "(osm_type IS NULL AND osm_id IS NULL AND osm_kind IS NULL AND osm_snapshot_at IS NULL AND osm_position IS NULL) OR "
    "(dataset_scope = 'live' AND osm_type IS NOT NULL AND osm_type IN ('node','way','relation') AND osm_id IS NOT NULL "
    "AND osm_id > 0 AND osm_kind IS NOT NULL AND osm_kind IN ('pharmacy','supermarket','convenience','community') "
    "AND osm_snapshot_at IS NOT NULL AND osm_position IS NOT NULL AND osm_position IN ('node','mapped_center'))"
)
SOURCE_NS = "(acquisition_method = 'openstreetmap') = (id LIKE 'osm-%')"


def upgrade():
    with op.batch_alter_table("catalogue_sources") as batch:
        batch.drop_constraint("ck_catalogue_acquisition", type_="check")
        batch.create_check_constraint("ck_catalogue_acquisition",
            "acquisition_method IN ('manual_csv','authorized_api','licensed_file','fictional','firecrawl','openstreetmap')")
        batch.create_check_constraint("ck_osm_source_namespace", SOURCE_NS)
        batch.add_column(sa.Column("license_url", sa.String(1000)))
        batch.add_column(sa.Column("geography_snapshot_at", sa.DateTime(timezone=True)))
    with op.batch_alter_table("catalogue_retailer_locations") as batch:
        batch.add_column(sa.Column("osm_type", sa.String(8)))
        batch.add_column(sa.Column("osm_id", sa.BigInteger()))
        batch.add_column(sa.Column("osm_kind", sa.String(16)))
        batch.add_column(sa.Column("osm_position", sa.String(16)))
        batch.add_column(sa.Column("osm_snapshot_at", sa.DateTime(timezone=True)))
        batch.add_column(sa.Column("osm_active", sa.Boolean(), nullable=False, server_default=sa.true()))
        batch.create_check_constraint("ck_osm_location_identity", OSM_IDENTITY)
        batch.create_unique_constraint("uq_osm_location_identity", ["dataset_scope", "osm_type", "osm_id"])
        batch.create_index("ix_osm_location_export", ["dataset_scope", "country_code", "osm_active", "osm_type", "osm_id"])
    with op.batch_alter_table("catalogue_listings") as batch:
        batch.create_check_constraint("ck_listing_no_osm_source", "source_id NOT LIKE 'osm-%'")
    op.create_table(
        "osm_geocoding_cache",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("result", sa.JSON(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_osm_geocoding_cache_expiry", "osm_geocoding_cache", ["expires_at"])
    if op.get_context().dialect.name == "postgresql":
        op.execute("ALTER TABLE osm_geocoding_cache ENABLE ROW LEVEL SECURITY")
        op.execute("REVOKE ALL ON osm_geocoding_cache FROM PUBLIC")
        for role in ("anon", "authenticated", "service_role"):
            op.execute(
                f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') "
                f"THEN EXECUTE 'REVOKE ALL ON osm_geocoding_cache FROM {role}'; END IF; END $$"
            )


def downgrade():
    raise RuntimeError("Use a forward repair to preserve the imported geographic evidence.")
