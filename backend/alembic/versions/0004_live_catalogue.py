"""Add live catalogue, community access and collector audit.

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

COUNTRIES = "'BZ','GT','HN','SV','NI','CR','PA'"
CURRENCIES = "'BZD','GTQ','HNL','USD','NIO','CRC','PAB','MXN','CAD','EUR'"


def date(name, **kwargs):
    return sa.Column(name, sa.DateTime(timezone=True), **kwargs)


def upgrade() -> None:
    for table in ("demo_sessions", "saved_plans"):
        op.add_column(table, sa.Column("dataset_scope", sa.String(8), nullable=False, server_default="demo"))
    with op.batch_alter_table("catalogue_sources") as batch:
        batch.add_column(sa.Column("country_code", sa.String(2)))
        batch.add_column(sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column("collector_config", sa.JSON()))
        batch.add_column(date("next_due_at"))
        batch.add_column(date("last_success_at"))
        batch.drop_constraint("ck_catalogue_source_scope", type_="check")
        batch.create_check_constraint(
            "ck_catalogue_source_scope", "dataset_scope IN ('demo', 'research', 'live')"
        )
        batch.drop_constraint("ck_catalogue_acquisition", type_="check")
        batch.create_check_constraint(
            "ck_catalogue_acquisition",
            "acquisition_method IN ('manual_csv','authorized_api','licensed_file','fictional','firecrawl')",
        )
        batch.create_index("ix_catalogue_source_due", ["dataset_scope", "enabled", "next_due_at"])
    with op.batch_alter_table("catalogue_products") as batch:
        batch.drop_constraint("ck_catalogue_product_scope", type_="check")
        batch.create_check_constraint(
            "ck_catalogue_product_scope", "dataset_scope IN ('demo','research','live')"
        )
    with op.batch_alter_table("catalogue_listings") as batch:
        batch.add_column(sa.Column("locality_id", sa.String(12)))
        batch.add_column(sa.Column("coverage_scope", sa.String(16)))
        batch.drop_constraint("ck_catalogue_country", type_="check")
        batch.create_check_constraint(
            "ck_catalogue_country",
            f"country_code IN ({COUNTRIES}) AND (dataset_scope = 'live' OR country_code = 'CR')",
        )
        batch.create_index(
            "ix_catalogue_listing_public", ["dataset_scope", "country_code", "publication_status"]
        )
    with op.batch_alter_table("catalogue_price_observations") as batch:
        for name in ("price_amount", "mandatory_fee_amount", "delivery_fee_amount"):
            batch.add_column(sa.Column(name, sa.Numeric(16, 4)))
        batch.drop_constraint("ck_catalogue_currency", type_="check")
        batch.create_check_constraint(
            "ck_catalogue_currency",
            f"currency IN ({CURRENCIES}) AND (dataset_scope = 'live' OR currency = 'CRC')",
        )
        batch.create_check_constraint(
            "ck_catalogue_original_amounts",
            "price_amount >= 0 AND mandatory_fee_amount >= 0 AND delivery_fee_amount >= 0",
        )

    op.create_table(
        "catalogue_availability_observations",
        sa.Column("dataset_scope", sa.String(8), primary_key=True),
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("listing_id", sa.String(64), nullable=False),
        sa.Column("source_id", sa.String(64), nullable=False),
        date("observed_at", nullable=False),
        date("ingestion_at", nullable=False),
        sa.Column("availability", sa.String(16), nullable=False),
        sa.Column("stock_units", sa.Integer()),
        sa.ForeignKeyConstraint(
            ["dataset_scope", "listing_id", "source_id"],
            ["catalogue_listings.dataset_scope", "catalogue_listings.id", "catalogue_listings.source_id"],
        ),
        sa.UniqueConstraint("dataset_scope", "listing_id", "observed_at"),
        sa.CheckConstraint("stock_units >= 0", name="ck_catalogue_availability_units"),
    )
    op.create_index(
        "ix_catalogue_availability_date",
        "catalogue_availability_observations",
        ["dataset_scope", "listing_id", "observed_at"],
    )
    op.create_table(
        "catalogue_collector_leases",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("owner", sa.String(36), nullable=False),
        date("expires_at", nullable=False),
    )
    op.create_table(
        "catalogue_ingestion_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("source_id", sa.String(64)),
        date("started_at", nullable=False),
        date("finished_at"),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("estimated_credits", sa.Integer(), nullable=False),
        sa.Column("reported_credits", sa.Integer()),
        sa.Column("counts", sa.JSON(), nullable=False),
        sa.Column("items", sa.JSON(), nullable=False),
    )
    op.create_index("ix_catalogue_ingestion_runs_started_at", "catalogue_ingestion_runs", ["started_at"])
    op.create_table(
        "community_programs",
        sa.Column("dataset_scope", sa.String(8), primary_key=True),
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("source_id", sa.String(64), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("organization", sa.String(200), nullable=False),
        sa.Column("country", sa.String(2), nullable=False),
        sa.Column("locality_id", sa.String(12)),
        sa.Column("source_url", sa.String(1000), nullable=False),
        sa.Column("contact_url", sa.String(1000)),
        sa.Column("access_type", sa.String(16), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        date("verified_at"),
        date("starts_at"),
        date("ends_at"),
        sa.ForeignKeyConstraint(
            ["dataset_scope", "source_id"], ["catalogue_sources.dataset_scope", "catalogue_sources.id"]
        ),
    )
    op.create_index(
        "ix_community_program_country", "community_programs", ["dataset_scope", "country", "status"]
    )
    op.create_table(
        "partnership_inquiries",
        sa.Column("id", sa.String(36), primary_key=True),
        date("created_at", nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("organization", sa.String(150), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("country", sa.String(2), nullable=False),
        sa.Column("partner_type", sa.String(24), nullable=False),
        sa.Column("message", sa.String(2000), nullable=False),
        sa.Column("notice_version", sa.String(24), nullable=False),
    )
    if op.get_context().dialect.name == "postgresql":
        for table in (
            "catalogue_collector_leases",
            "catalogue_ingestion_runs",
            "community_programs",
            "partnership_inquiries",
            "catalogue_sources",
            "catalogue_products",
            "catalogue_variants",
            "catalogue_retailers",
            "catalogue_listings",
            "catalogue_price_observations",
            "catalogue_import_batches",
            "catalogue_duplicate_candidates",
            "catalogue_availability_observations",
            "catalog_records",
            "demo_sessions",
            "saved_plans",
            "demand_signals",
            "demand_releases",
        ):
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            op.execute(f"REVOKE ALL ON {table} FROM PUBLIC")
            for role in ("anon", "authenticated", "service_role"):
                op.execute(
                    f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') "
                    f"THEN EXECUTE 'REVOKE ALL ON {table} FROM {role}'; END IF; END $$"
                )


def downgrade() -> None:
    raise RuntimeError(
        "Use a forward repair or restore a reviewed backup. Downgrading would lose live records."
    )
