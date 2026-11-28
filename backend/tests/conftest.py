import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import make_engine
from app.main import create_app
from app.models import Base, utcnow
from app.seed import seed


@pytest.fixture
def settings(tmp_path):
    return Settings(
        app_env="test",
        dataset_scope="demo",
        database_url=f"sqlite:///{(tmp_path / 'demo.sqlite').as_posix()}",
        ai_enabled=False,
        google_places_api_key="",
        firecrawl_api_key="",
    )


@pytest.fixture
def engine(settings):
    engine = make_engine(settings.db_url)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        seed(db, utcnow())
    yield engine
    engine.dispose()


@pytest.fixture
def api(settings, engine):
    with TestClient(create_app(settings)) as client:
        yield client
