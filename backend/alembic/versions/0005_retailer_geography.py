"""Add scoped retailer branches and public community distribution geography."""

import hashlib
import json
from datetime import UTC, datetime

import sqlalchemy as sa

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

COUNTRIES = "'BZ','GT','HN','SV','NI','CR','PA'"
COORDINATES = (
    "(latitude IS NULL AND longitude IS NULL) OR "
    "(latitude IS NOT NULL AND longitude IS NOT NULL AND latitude BETWEEN -90 AND 90 "
    "AND longitude BETWEEN -180 AND 180 AND location_source_url IS NOT NULL "
    "AND location_verified_at IS NOT NULL)"
)
BRANCHES = "catalogue_retailer_locations"
PROGRAM_SITES = "community_distribution_locations"


def geo_columns():
    return (
        sa.Column("dataset_scope", sa.String(8), primary_key=True),
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("country_code", sa.String(2), nullable=False),
        sa.Column("external_location_id", sa.String(200)),
        sa.Column("administrative_area_1", sa.String(200)),
        sa.Column("administrative_area_2", sa.String(200)),
        sa.Column("administrative_area_3", sa.String(200)),
        sa.Column("locality", sa.String(200)),
        sa.Column("locality_id", sa.String(12)),
        sa.Column("neighborhood", sa.String(200)),
        sa.Column("street_address", sa.String(300)),
        sa.Column("postal_code", sa.String(32)),
        sa.Column("formatted_address", sa.String(500)),
        sa.Column("latitude", sa.Float()),
        sa.Column("longitude", sa.Float()),
        sa.Column("google_place_id", sa.String(255)),
        sa.Column("location_source_url", sa.String(1000)),
        sa.Column("location_verified_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def create_locations():
    op.create_table(
        BRANCHES,
        *geo_columns(),
        sa.Column("retailer_id", sa.String(64), nullable=False),
        sa.Column("branch_name", sa.String(200)),
        sa.ForeignKeyConstraint(
            ["dataset_scope", "retailer_id"], ["catalogue_retailers.dataset_scope", "catalogue_retailers.id"]
        ),
        sa.UniqueConstraint(
            "dataset_scope", "id", "retailer_id", "country_code", name="uq_retailer_location_owner"
        ),
        sa.UniqueConstraint(
            "dataset_scope", "retailer_id", "external_location_id", name="uq_retailer_location_external"
        ),
        sa.UniqueConstraint(
            "dataset_scope", "retailer_id", "google_place_id", name="uq_retailer_location_google"
        ),
        sa.CheckConstraint(f"country_code IN ({COUNTRIES})", name="ck_retailer_location_country"),
        sa.CheckConstraint(COORDINATES, name="ck_retailer_location_coordinates"),
    )
    with op.batch_alter_table("community_programs") as batch:
        batch.create_unique_constraint("uq_community_program_country", ["dataset_scope", "id", "country"])
    op.create_table(
        PROGRAM_SITES,
        *geo_columns(),
        sa.Column("program_id", sa.String(64), nullable=False),
        sa.Column("site_name", sa.String(200)),
        sa.ForeignKeyConstraint(
            ["dataset_scope", "program_id", "country_code"],
            ["community_programs.dataset_scope", "community_programs.id", "community_programs.country"],
            name="fk_distribution_program_country",
        ),
        sa.UniqueConstraint(
            "dataset_scope", "program_id", "external_location_id", name="uq_distribution_location_external"
        ),
        sa.UniqueConstraint(
            "dataset_scope", "program_id", "google_place_id", name="uq_distribution_location_google"
        ),
        sa.CheckConstraint(f"country_code IN ({COUNTRIES})", name="ck_distribution_location_country"),
        sa.CheckConstraint(COORDINATES, name="ck_distribution_location_coordinates"),
    )
    for table in (BRANCHES, PROGRAM_SITES):
        op.create_index(
            f"ix_{table}_area",
            table,
            ["dataset_scope", "country_code", "administrative_area_1", "locality_id"],
        )
    with op.batch_alter_table("catalogue_listings") as batch:
        batch.add_column(sa.Column("retailer_location_id", sa.String(64)))
        batch.create_foreign_key(
            "fk_listing_retailer_location",
            BRANCHES,
            ["dataset_scope", "retailer_location_id", "retailer_id", "country_code"],
            ["dataset_scope", "id", "retailer_id", "country_code"],
        )
        batch.create_index("ix_listing_retailer_location", ["dataset_scope", "retailer_location_id"])


def backfill(connection):
    rows = (
        connection.execute(
            sa.text("""
        SELECT dataset_scope, id, retailer_id, country_code, store_reference, locality_id
        FROM catalogue_listings
        WHERE coverage_scope = 'branch' AND store_reference IS NOT NULL
        ORDER BY dataset_scope, id
    """)
        )
        .mappings()
        .all()
    )
    ids = {}
    now = datetime.now(UTC)
    for row in rows:
        name = row["store_reference"].strip()
        if not name:
            continue
        scope, retailer, country, locality = (
            row[k] for k in ("dataset_scope", "retailer_id", "country_code", "locality_id")
        )
        # A reused name without a locality is not sufficient to merge recorded branches.
        criteria = (scope, retailer, country, name, locality or ("listing", row["id"]))
        if criteria not in ids:
            branch_id = hashlib.sha256(json.dumps(criteria).encode()).hexdigest()
            ids[criteria] = branch_id
            connection.execute(
                sa.text("""
                INSERT INTO catalogue_retailer_locations
                  (dataset_scope,id,retailer_id,country_code,branch_name,locality_id,created_at,updated_at)
                VALUES (:scope,:branch,:retailer,:country,:name,:locality,:now,:now)
            """),
                dict(
                    scope=scope,
                    branch=branch_id,
                    retailer=retailer,
                    country=country,
                    name=name,
                    locality=locality,
                    now=now,
                ),
            )
        connection.execute(
            sa.text("""
            UPDATE catalogue_listings SET retailer_location_id=:branch WHERE dataset_scope=:scope AND id=:listing
        """),
            dict(branch=ids[criteria], scope=scope, listing=row["id"]),
        )


def spatial(connection):
    namespace = connection.scalar(
        sa.text("""
        SELECT n.nspname FROM pg_extension e JOIN pg_namespace n ON n.oid=e.extnamespace WHERE e.extname='postgis'
    """)
    )
    if namespace is None:
        available = connection.scalar(sa.text("SELECT 1 FROM pg_available_extensions WHERE name='postgis'"))
        if not available:
            return
        connection.exec_driver_sql("CREATE SCHEMA IF NOT EXISTS extensions")
        connection.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS postgis WITH SCHEMA extensions")
        namespace = connection.scalar(
            sa.text("""
            SELECT n.nspname FROM pg_extension e JOIN pg_namespace n ON n.oid=e.extnamespace WHERE e.extname='postgis'
        """)
        )
    schema = connection.dialect.identifier_preparer.quote_schema(namespace)
    for table in (BRANCHES, PROGRAM_SITES):
        connection.exec_driver_sql(
            f"CREATE INDEX ix_{table}_geography ON {table} USING gist "
            f"(CAST({schema}.st_setsrid({schema}.st_makepoint(longitude, latitude), 4326) AS {schema}.geography))"
        )


def upgrade():
    create_locations()
    if op.get_context().as_sql:
        raise RuntimeError(
            "Revision 0005 needs a database connection to inspect PostGIS and preserve recorded branches"
        )
    connection = op.get_bind()
    backfill(connection)
    if connection.dialect.name == "postgresql":
        spatial(connection)
        for table in (BRANCHES, PROGRAM_SITES):
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            op.execute(f"REVOKE ALL ON {table} FROM PUBLIC")
            for role in ("anon", "authenticated", "service_role"):
                op.execute(
                    f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') "
                    f"THEN EXECUTE 'REVOKE ALL ON {table} FROM {role}'; END IF; END $$"
                )


def downgrade():
    raise RuntimeError(
        "Use a forward repair. Downgrading would discard recorded branch and distribution evidence."
    )
