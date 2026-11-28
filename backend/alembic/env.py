from alembic import context
from app.catalogue import models as catalogue_models
from app.config import Settings
from app.database import make_engine
from app.models import Base

assert catalogue_models.Source.metadata is Base.metadata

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
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
        if sqlite:
            if connection.exec_driver_sql("PRAGMA foreign_key_check").first():
                raise RuntimeError("SQLite migration created a foreign-key violation")
            connection.commit()
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
