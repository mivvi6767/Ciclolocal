"""Add private structured metadata and deduplication to consented requests."""

import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("demand_signals") as batch:
        batch.add_column(sa.Column("event_key", sa.String(64), nullable=True))
        batch.add_column(sa.Column("market", sa.JSON(), nullable=True))
        batch.create_unique_constraint("uq_demand_signals_event_key", ["event_key"])


def downgrade():
    with op.batch_alter_table("demand_signals") as batch:
        batch.drop_constraint("uq_demand_signals_event_key", type_="unique")
        batch.drop_column("market")
        batch.drop_column("event_key")
