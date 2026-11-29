"""Permit reviewed, manually imported source evidence in prototype scope."""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

CONSTRAINT = "ck_preview_source_namespace"
PREFIX = "(dataset_scope = 'preview') = (id LIKE 'preview-%') AND "


def upgrade():
    with op.batch_alter_table("catalogue_sources") as batch:
        batch.drop_constraint(CONSTRAINT, type_="check")
        batch.create_check_constraint(
            CONSTRAINT, PREFIX + "(dataset_scope <> 'preview' OR acquisition_method IN ('firecrawl', 'manual_csv'))"
        )


def downgrade():
    with op.batch_alter_table("catalogue_sources") as batch:
        batch.drop_constraint(CONSTRAINT, type_="check")
        batch.create_check_constraint(CONSTRAINT, PREFIX + "(dataset_scope <> 'preview' OR acquisition_method = 'firecrawl')")
