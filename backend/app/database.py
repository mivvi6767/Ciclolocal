from sqlalchemy import create_engine, event
from sqlalchemy.engine import URL, Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


def make_engine(url: URL | str) -> Engine:
    options = {"pool_pre_ping": True, "hide_parameters": True}
    if str(url).startswith("sqlite"):
        options["connect_args"] = {"check_same_thread": False}
        if ":memory:" in str(url):
            options["poolclass"] = StaticPool
    if str(url).startswith("postgresql"):
        options["connect_args"] = {"connect_timeout": 5}
        if isinstance(url, URL) and url.port == 6543 and (url.host or "").endswith(".pooler.supabase.com"):
            options["connect_args"]["prepare_threshold"] = None
    engine = create_engine(url, **options)

    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def configure_sqlite(connection, _):
            from app.geography import great_circle_km

            connection.execute("PRAGMA foreign_keys=ON")
            connection.create_function("ciclolocal_distance_km", 4, great_circle_km, deterministic=True)

    return engine


def session_factory(engine: Engine):
    return sessionmaker(bind=engine, class_=Session, expire_on_commit=False)
