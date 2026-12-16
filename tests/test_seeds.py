from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.seeds.seed_demo import seed_demo
from app.seeds.seed_modulos import seed_modulos
from app.seeds.seed_roles_base import seed_roles_base


def test_seeds_idempotent():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    seed_modulos(db)
    seed_roles_base(db)
    seed_demo(db)
    # run again
    seed_modulos(db)
    seed_roles_base(db)
    seed_demo(db)
    db.close()


def test_schemas_import():
    from app.schemas.admin import (
        EstablecimientoForm,
    )
    from app.schemas.auth import LoginForm

    assert EstablecimientoForm
    assert LoginForm
