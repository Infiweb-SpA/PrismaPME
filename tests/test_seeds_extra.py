import runpy

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base


def test_seed_demo_no_roles():
    # seed_demo when roles missing returns early (line 37)
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    from app.seeds.seed_demo import seed_demo

    seed_demo(db)  # rol_sa is None -> early return
    db.close()


def test_seed_modulos_main():
    from app.core.database import Base, SessionLocal
    Base.metadata.create_all(bind=SessionLocal().bind)
    runpy.run_module("app.seeds.seed_modulos", run_name="__main__")


def test_seed_roles_base_main():
    from app.core.database import Base, SessionLocal
    Base.metadata.create_all(bind=SessionLocal().bind)
    runpy.run_module("app.seeds.seed_roles_base", run_name="__main__")


def test_seed_demo_main():
    from app.core.database import Base, SessionLocal
    Base.metadata.create_all(bind=SessionLocal().bind)
    runpy.run_module("app.seeds.seed_demo", run_name="__main__")
