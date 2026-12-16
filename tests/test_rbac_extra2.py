import re

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.core_auth import AnioEscolar, EstadoAnio, Usuario, UsuarioEstablecimientoRol


def test_inactive_user_current_user(client, db_session):
    u = Usuario(email="inactive@x.cl", nombre="Inactive", password_hash=hash_password("p"), activo=False)
    db_session.add(u)
    db_session.flush()
    db_session.add(UsuarioEstablecimientoRol(usuario_id=u.id, establecimiento_id=1, rol_id=1))
    db_session.commit()
    r = client.get("/login")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    client.post(
        "/login",
        data={
            "email": "admin@pme.cl",
            "password": "admin123",
            "establecimiento_id": "1",
            "anio_escolar_id": "1",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    user = db_session.query(Usuario).filter(Usuario.email == "admin@pme.cl").first()
    user.activo = False
    db_session.commit()
    r = client.get("/admin", follow_redirects=False)
    assert r.status_code == 401
    user.activo = True
    db_session.commit()


def test_sidebar_global_closed_year_level2():
    from starlette.requests import Request

    from app.core.database import Base
    from app.core.database import SessionLocal as SL
    from app.core.rbac import modulos_para_sidebar
    from app.models.core_auth import Rol
    from app.seeds.seed_demo import seed_demo
    from app.seeds.seed_modulos import seed_modulos
    from app.seeds.seed_roles_base import seed_roles_base
    Base.metadata.create_all(bind=SL().bind)
    db = SessionLocal()
    seed_modulos(db)
    seed_roles_base(db)
    seed_demo(db)
    try:
        rol = db.query(Rol).filter(Rol.nombre == "UTP").first()
        u = Usuario(email="cov_utp@x.cl", nombre="CovUTP", password_hash=hash_password("p"), activo=True)
        db.add(u)
        db.flush()
        db.add(UsuarioEstablecimientoRol(usuario_id=u.id, establecimiento_id=1, rol_id=rol.id))
        anio = db.get(AnioEscolar, 1)
        prev_state = anio.estado
        anio.estado = EstadoAnio.CERRADO
        db.commit()

        scope = {
            "type": "http",
            "headers": [],
            "session": {"user_id": u.id, "establecimiento_id": 1, "anio_escolar_id": 1},
        }
        req = Request(scope)
        res = modulos_para_sidebar(req)
        assert isinstance(res, list)
        assert len(res) > 0
    finally:
        u2 = db.query(Usuario).filter(Usuario.email == "cov_utp@x.cl").first()
        if u2:
            db.query(UsuarioEstablecimientoRol).filter(UsuarioEstablecimientoRol.usuario_id == u2.id).delete()
            db.delete(u2)
        anio = db.get(AnioEscolar, 1)
        if anio:
            anio.estado = prev_state
        db.commit()
        db.close()


def test_sidebar_global_no_assignment():
    from starlette.requests import Request

    from app.core.database import Base, SessionLocal
    from app.core.database import SessionLocal as SL
    from app.core.rbac import modulos_para_sidebar
    from app.core.security import hash_password
    from app.models.core_auth import Usuario
    Base.metadata.create_all(bind=SL().bind)
    db = SessionLocal()
    try:
        u = Usuario(email="cov_noasig@x.cl", nombre="NA", password_hash=hash_password("p"), activo=True)
        db.add(u)
        db.commit()
        scope = {
            "type": "http",
            "headers": [],
            "session": {"user_id": u.id, "establecimiento_id": 1, "anio_escolar_id": 1},
        }
        req = Request(scope)
        assert modulos_para_sidebar(req) == []
    finally:
        u2 = db.query(Usuario).filter(Usuario.email == "cov_noasig@x.cl").first()
        if u2:
            db.delete(u2)
        db.commit()
        db.close()


def test_sidebar_global_anio_none():
    from starlette.requests import Request

    from app.core.database import Base, SessionLocal
    from app.core.database import SessionLocal as SL
    from app.core.rbac import modulos_para_sidebar
    from app.models.core_auth import Usuario
    from app.seeds.seed_demo import seed_demo
    from app.seeds.seed_modulos import seed_modulos
    from app.seeds.seed_roles_base import seed_roles_base
    Base.metadata.create_all(bind=SL().bind)
    db = SessionLocal()
    seed_modulos(db)
    seed_roles_base(db)
    seed_demo(db)
    try:
        u = db.query(Usuario).filter(Usuario.email == "admin@pme.cl").first()
        scope = {
            "type": "http",
            "headers": [],
            "session": {"user_id": u.id, "establecimiento_id": 1, "anio_escolar_id": 999},
        }
        req = Request(scope)
        res = modulos_para_sidebar(req)
        assert isinstance(res, list)
    finally:
        db.close()
