"""Add reversible scoped canonical membership and private AI decisions."""

import sqlalchemy as sa

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

TABLES = {
    "catalogue_product_membership": "catalogue_products",
    "catalogue_variant_membership": "catalogue_variants",
}


def protect(name):
    if op.get_context().dialect.name != "postgresql":
        return
    op.execute(f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY")
    op.execute(f"REVOKE ALL ON {name} FROM PUBLIC")
    for role in ("anon", "authenticated", "service_role"):
        op.execute(f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') "
                   f"THEN EXECUTE 'REVOKE ALL ON {name} FROM {role}'; END IF; END $$")


def upgrade():
    op.create_table(
        "catalogue_ai_decisions",
        sa.Column("dataset_scope", sa.String(8), primary_key=True),
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("stage", sa.String(24), nullable=False),
        sa.Column("target_id", sa.String(64), nullable=False),
        sa.Column("candidate_id", sa.String(64)),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("model", sa.String(160)),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("decision", sa.JSON()),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_catalogue_ai_work", "catalogue_ai_decisions", ["dataset_scope", "stage", "status", "updated_at"])
    protect("catalogue_ai_decisions")
    for name, target in TABLES.items():
        op.create_table(
            name,
            sa.Column("dataset_scope", sa.String(8), primary_key=True),
            sa.Column("id", sa.String(64), primary_key=True),
            sa.Column("canonical_id", sa.String(64), nullable=False),
            sa.Column("decision_id", sa.String(64), nullable=False),
            sa.ForeignKeyConstraint(["dataset_scope", "id"], [target + ".dataset_scope", target + ".id"]),
            sa.ForeignKeyConstraint(["dataset_scope", "canonical_id"], [target + ".dataset_scope", target + ".id"]),
            sa.ForeignKeyConstraint(["dataset_scope", "decision_id"],
                                    ["catalogue_ai_decisions.dataset_scope", "catalogue_ai_decisions.id"]),
            sa.CheckConstraint("id <> canonical_id"),
        )
        op.create_index("ix_" + name + "_root", name, ["dataset_scope", "canonical_id"])
        protect(name)


def downgrade():
    raise RuntimeError("Use a forward repair to preserve membership and reconciliation evidence.")
