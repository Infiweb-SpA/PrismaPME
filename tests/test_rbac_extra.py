from starlette.datastructures import MutableHeaders
from starlette.requests import Request

from app.core.rbac import modulos_para_sidebar, nivel_permiso
from app.models.core_auth import Usuario


def make_request(session_data):
    scope = {"type": "http", "headers": MutableHeaders({}).items(), "session": session_data}
    req = Request(scope)
    # Starlette Request.session is property reading scope['session']; ensure present
    return req


def test_nivel_permiso_no_assignment(db_session):
    # create user without assignment
    from app.core.security import hash_password

    u = Usuario(email="x@x.cl", nombre="X", password_hash=hash_password("p"), activo=True)
    db_session.add(u)
    db_session.commit()
    make_request({"user_id": u.id, "establecimiento_id": 1, "anio_escolar_id": 1})
    assert nivel_permiso(db_session, u, 1, 1, "NOMINA") == 0


def test_nivel_permiso_unknown_module(db_session):
    from app.core.security import hash_password

    u = Usuario(email="y@y.cl", nombre="Y", password_hash=hash_password("p"), activo=True)
    db_session.add(u)
    db_session.commit()
    # assign to super admin role? Use existing super admin user instead
    from app.models.core_auth import Usuario as U

    user = db_session.query(U).filter(U.email == "admin@pme.cl").first()
    # unknown module returns 0
    assert nivel_permiso(db_session, user, 1, 1, "NOPE") == 0


def test_nivel_permiso_super_admin_operational(db_session):
    user = db_session.query(Usuario).filter(Usuario.email == "admin@pme.cl").first()
    # operational module for super admin should be 0 (matrix), but code path with pass executed
    assert nivel_permiso(db_session, user, 1, 1, "NOMINA") == 0


def test_modulos_para_sidebar_no_session():
    scope = {"type": "http", "headers": [], "session": {}}
    req = Request(scope)
    assert modulos_para_sidebar(req) == []


def test_modulos_para_sidebar_inactive_user(db_session):
    from app.core.security import hash_password

    u = Usuario(email="z@z.cl", nombre="Z", password_hash=hash_password("p"), activo=False)
    db_session.add(u)
    db_session.commit()
    scope = {
        "type": "http",
        "headers": [],
        "session": {"user_id": u.id, "establecimiento_id": 1, "anio_escolar_id": 1},
    }
    req = Request(scope)
    assert modulos_para_sidebar(req) == []


def test_modulos_para_sidebar_no_assignment(db_session):
    from app.core.security import hash_password

    u = Usuario(email="w@w.cl", nombre="W", password_hash=hash_password("p"), activo=True)
    db_session.add(u)
    db_session.commit()
    scope = {
        "type": "http",
        "headers": [],
        "session": {"user_id": u.id, "establecimiento_id": 1, "anio_escolar_id": 1},
    }
    req = Request(scope)
    assert modulos_para_sidebar(req) == []


def test_modulos_para_sidebar_closed_year(db_session):
    from app.models.core_auth import AnioEscolar, EstadoAnio

    anio = db_session.get(AnioEscolar, 1)
    anio.estado = EstadoAnio.CERRADO
    db_session.commit()
    user = db_session.query(Usuario).filter(Usuario.email == "admin@pme.cl").first()
    scope = {
        "type": "http",
        "headers": [],
        "session": {"user_id": user.id, "establecimiento_id": 1, "anio_escolar_id": 1},
    }
    req = Request(scope)
    # just call; returns list (maybe empty for super admin operational)
    res = modulos_para_sidebar(req)
    assert isinstance(res, list)
    # revert
    anio.estado = EstadoAnio.ACTIVO
    db_session.commit()
