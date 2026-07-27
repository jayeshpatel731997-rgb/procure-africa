import os
import shutil
import tempfile
from pathlib import Path

import pytest
from sqlalchemy.orm import Session


_TEST_DIRECTORY = Path(tempfile.mkdtemp(prefix="procure-africa-tests-"))
_TEST_DATABASE = _TEST_DIRECTORY / "api-tests.db"

os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DATABASE.as_posix()}"
os.environ["AUTO_MIGRATE"] = "true"
os.environ["DEMO_SEED_ENABLED"] = "true"


@pytest.fixture(scope="session", autouse=True)
def prepared_database():
    from app.database import engine
    from app.main import initialise_database

    initialise_database()
    yield
    engine.dispose()
    shutil.rmtree(_TEST_DIRECTORY, ignore_errors=True)


@pytest.fixture
def db_session():
    from app.database import engine

    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)
    try:
        yield session
    finally:
        session.close()
        if transaction.is_active:
            transaction.rollback()
        connection.close()
