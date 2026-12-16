import re

from app.core.security import constant_time_compare, hash_password, new_csrf_token, verify_password
from app.services.auth_service import (
    authenticate,
    get_user_by_email,
    get_user_role_for_establecimiento,
)


def test_login_anios(client):
    r = client.get("/login/anios?establecimiento_id=1")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_security_helpers():
    h = hash_password("abc")
    assert verify_password("abc", h) is True
    assert verify_password("wrong", h) is False
    assert constant_time_compare("a", "a") is True
    assert constant_time_compare("a", "b") is False
    assert len(new_csrf_token()) > 10


def test_auth_service_functions(db_session):
    user = get_user_by_email(db_session, "admin@pme.cl")
    assert user is not None
    assert authenticate(db_session, "admin@pme.cl", "admin123") is not None
    assert authenticate(db_session, "admin@pme.cl", "bad") is None
    assert authenticate(db_session, "nope@x.cl", "bad") is None
    asig = get_user_role_for_establecimiento(db_session, user.id, 1)
    assert asig is not None


def test_switch_context(client):
    # login first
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
    # get new csrf from home? home no form; use admin page
    r = client.get("/admin/anios")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.post(
        "/contexto",
        data={"establecimiento_id": "1", "anio_escolar_id": "1", "csrf_token": csrf},
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)


def test_switch_context_invalid_csrf(client):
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
    r = client.post(
        "/contexto",
        data={"establecimiento_id": "1", "anio_escolar_id": "1", "csrf_token": "bad"},
        follow_redirects=False,
    )
    assert r.status_code == 400


def test_switch_context_no_access(client):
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
    r = client.get("/admin/anios")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.post(
        "/contexto",
        data={"establecimiento_id": "999", "anio_escolar_id": "1", "csrf_token": csrf},
        follow_redirects=False,
    )
    assert r.status_code == 403
