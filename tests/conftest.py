# ruff: noqa: E402
import os
from pathlib import Path

# Los tests nunca deben tocar la base de datos real del desarrollador.
TEST_DB = Path(__file__).resolve().parent.parent / "test_prismapme.db"
os.environ["PRISMAPME_DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
if TEST_DB.exists():
    TEST_DB.unlink()

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.seeds.seed_buenas_practicas import seed_buenas_practicas
from app.seeds.seed_demo import seed_demo
from app.seeds.seed_estandares import seed_estandares
from app.seeds.seed_modulos import seed_modulos
from app.seeds.seed_roles_base import seed_roles_base


@pytest.fixture(scope="session", autouse=True)
def _cleanup_test_db():
    yield
    try:
        from app.core.database import engine

        engine.dispose()
    except Exception:  # noqa: BLE001
        pass
    try:
        if TEST_DB.exists():
            TEST_DB.unlink()
    except OSError:
        pass


@pytest.fixture
def db_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture
def db_session(db_engine):
    Session = sessionmaker(bind=db_engine, autoflush=False, autocommit=False)
    session = Session()
    seed_modulos(session)
    seed_roles_base(session)
    seed_demo(session)
    seed_estandares(session)
    seed_buenas_practicas(session)
    yield session
    session.close()


@pytest.fixture
def client(db_session, db_engine):
    Session = sessionmaker(bind=db_engine, autoflush=False, autocommit=False)

    def override_get_db():
        s = Session()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    # ensure tables exist (already)
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
