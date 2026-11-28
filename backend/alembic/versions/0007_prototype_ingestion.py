"""Isolate the prototype catalogue and track automated discovery evidence."""

import sqlalchemy as sa

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("catalogue_sources") as batch:
        batch.drop_constraint("ck_catalogue_source_scope", type_="check")
        batch.create_check_constraint("ck_catalogue_source_scope", "dataset_scope IN ('demo','research','live','preview')")
        batch.create_check_constraint(
            "ck_preview_source_namespace",
            "(dataset_scope = 'preview') = (id LIKE 'preview-%') AND "
            "(dataset_scope <> 'preview' OR acquisition_method = 'firecrawl')",
        )
        batch.add_column(sa.Column("collection_status", sa.String(16)))
        batch.add_column(sa.Column("commercial_reuse_status", sa.String(16)))
        batch.add_column(sa.Column("collection_checked_at", sa.DateTime(timezone=True)))
        batch.add_column(sa.Column("collection_evidence", sa.JSON()))
    with op.batch_alter_table("catalogue_products") as batch:
        batch.drop_constraint("ck_catalogue_product_scope", type_="check")
        batch.create_check_constraint("ck_catalogue_product_scope", "dataset_scope IN ('demo','research','live','preview')")
    with op.batch_alter_table("catalogue_listings") as batch:
        batch.drop_constraint("ck_catalogue_country", type_="check")
        batch.create_check_constraint(
            "ck_catalogue_country",
            "country_code IN ('BZ','GT','HN','SV','NI','CR','PA') "
            "AND (dataset_scope IN ('live','preview') OR country_code = 'CR')",
        )
        batch.create_check_constraint("ck_preview_listing_staged", "dataset_scope <> 'preview' OR publication_status <> 'published'")
    with op.batch_alter_table("catalogue_price_observations") as batch:
        batch.drop_constraint("ck_catalogue_currency", type_="check")
        batch.create_check_constraint(
            "ck_catalogue_currency", "currency IN ('BZD','GTQ','HNL','USD','NIO','CRC','PAB','MXN','CAD','EUR') "
            "AND (dataset_scope IN ('live','preview') OR currency = 'CRC')",
        )
    op.add_column("catalogue_ingestion_runs", sa.Column("operation", sa.String(24), nullable=False, server_default="production"))
    op.create_table(
        "catalogue_prototype_pages",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("dataset_scope", sa.String(8), nullable=False),
        sa.Column("source_id", sa.String(64), nullable=False),
        sa.Column("url", sa.String(1000), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("discovered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("checked_at", sa.DateTime(timezone=True)),
        sa.Column("collected_at", sa.DateTime(timezone=True)),
        sa.Column("price_checked_at", sa.DateTime(timezone=True)),
        sa.Column("stock_checked_at", sa.DateTime(timezone=True)),
        sa.Column("facts", sa.JSON()),
        sa.ForeignKeyConstraint(["dataset_scope", "source_id"], ["catalogue_sources.dataset_scope", "catalogue_sources.id"]),
        sa.UniqueConstraint("source_id", "url", "kind", name="uq_prototype_source_url_kind"),
        sa.CheckConstraint("dataset_scope = 'preview' AND kind IN ('product','community')", name="ck_prototype_page_scope"),
    )
    op.create_index("ix_prototype_page_work", "catalogue_prototype_pages", ["kind", "collected_at", "checked_at"])
    if op.get_context().dialect.name == "postgresql":
        op.execute("ALTER TABLE catalogue_prototype_pages ENABLE ROW LEVEL SECURITY")
        op.execute("REVOKE ALL ON catalogue_prototype_pages FROM PUBLIC")
        for role in ("anon", "authenticated", "service_role"):
            op.execute(
                f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') "
                f"THEN EXECUTE 'REVOKE ALL ON catalogue_prototype_pages FROM {role}'; END IF; END $$"
            )


def downgrade():
    raise RuntimeError("Use a forward repair to preserve the prototype catalogue and audit evidence.")
