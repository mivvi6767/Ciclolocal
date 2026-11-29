"""Store independently sourced regional market evidence."""

import sqlalchemy as sa

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "market_research",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("country", sa.String(2), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.CheckConstraint("country IN ('BZ','CR','GT','HN','NI','PA','SV')", name="ck_market_research_country"),
        sa.CheckConstraint(
            "kind IN ('indicator','trade','finding','supplier','programme','procurement','wholesale','material')",
            name="ck_market_research_kind",
        ),
    )
    op.create_index("ix_market_research_country_kind", "market_research", ["country", "kind"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE market_research ENABLE ROW LEVEL SECURITY")
        op.execute("REVOKE ALL ON market_research FROM PUBLIC")
        for role in ("anon", "authenticated"):
            op.execute(
                f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') "
                f"THEN EXECUTE 'REVOKE ALL ON market_research FROM {role}'; END IF; END $$"
            )


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT EXISTS (SELECT 1 FROM market_research)")):
        raise RuntimeError("Export and relocate market research before downgrading")
    op.drop_table("market_research")
