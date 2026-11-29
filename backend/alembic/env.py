from sqlalchemy import text

from alembic import context
from app.catalogue import identity_models
from app.catalogue import models as catalogue_models
from app.config import Settings
from app.database import make_engine
from app.market.research import MarketResearchRecord
from app.models import Base

assert catalogue_models.Source.metadata is identity_models.ProductMembership.metadata is MarketResearchRecord.metadata is Base.metadata

SPATIAL_INDEXES = {
    "ix_catalogue_retailer_locations_geography",
    "ix_community_distribution_locations_geography",
}


def include_objects(connection):
    postgis_reference_table = connection.dialect.name == "postgresql" and connection.scalar(text("""
        SELECT EXISTS (
            SELECT 1 FROM pg_depend d JOIN pg_extension e ON e.oid = d.refobjid
            WHERE e.extname = 'postgis' AND d.classid = 'pg_class'::regclass
              AND d.refclassid = 'pg_extension'::regclass AND d.deptype = 'e'
              AND d.objid = to_regclass('spatial_ref_sys')
        )
    """))

    def include_object(obj, name, type_, reflected, compare_to):
        # The GiST expressions use the installed extension's namespace, which
        # can vary between installations. Verify these indexes independently.
        if reflected and type_ == "index" and name in SPATIAL_INDEXES:
            return False
        return not (reflected and type_ == "table" and postgis_reference_table and name == "spatial_ref_sys")

    return include_object


url = Settings().migration_db_url
if url is None:
    raise RuntimeError("Set a PostgreSQL DATABASE_URL or MIGRATION_DATABASE_URL before running Alembic")

if context.is_offline_mode():
    context.configure(url=url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with make_engine(url).connect() as connection:
        sqlite = connection.dialect.name == "sqlite"
        if sqlite:
            connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            connection.commit()
        include_object = include_objects(connection)
        if connection.in_transaction():
            connection.commit()
        context.configure(connection=connection, target_metadata=Base.metadata, include_object=include_object)
        with context.begin_transaction():
            context.run_migrations()
        if sqlite:
            if connection.exec_driver_sql("PRAGMA foreign_key_check").first():
                raise RuntimeError("SQLite migration created a foreign-key violation")
            connection.commit()
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
