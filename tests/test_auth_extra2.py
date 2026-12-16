import re

from app.core.database import get_db
from app.core.security import verify_password


def test_get_db_generator():
    gen = get_db()
    db = next(gen)
    assert db is not None
    gen.close()


def test_verify_password_malformed():
    assert verify_password("abc", "not-a-hash") is False


def test_login_invalid_establecimiento(client):
    r = client.get("/login")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.post(
        "/login",
        data={
            "email": "admin@pme.cl",
            "password": "admin123",
            "establecimiento_id": "2",
            "anio_escolar_id": "1",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code == 403


def test_login_invalid_anio(client):
    r = client.get("/login")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.post(
        "/login",
        data={
            "email": "admin@pme.cl",
            "password": "admin123",
            "establecimiento_id": "1",
            "anio_escolar_id": "999",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code == 400


def test_switch_context_unauthenticated(client):
    r = client.post(
        "/contexto",
        data={"establecimiento_id": "1", "anio_escolar_id": "1", "csrf_token": "x"},
        follow_redirects=False,
    )
    assert r.status_code == 401


def test_switch_context_invalid_anio(client):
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
        data={"establecimiento_id": "1", "anio_escolar_id": "999", "csrf_token": csrf},
        follow_redirects=False,
    )
    assert r.status_code == 400


def test_main_exception_handler_redirect(client):
    r = client.get("/admin", headers={"Accept": "text/html"}, follow_redirects=False)
    assert r.status_code in (303, 401)


def test_superadmin_login_sin_contexto(client):
    r = client.get("/login")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.post(
        "/login",
        data={
            "email": "admin@pme.cl",
            "password": "admin123",
            "establecimiento_id": "",
            "anio_escolar_id": "",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    assert r.headers["location"] == "/"

    r = client.get("/")
    assert r.status_code == 200
    assert "Ciclo de Mejora Prisma PME" in r.text

    r = client.get("/admin")
    assert r.status_code == 200
    assert "Administración de accesos y roles" in r.text

    r = client.get("/admin/establecimientos")
    assert r.status_code == 200

    r = client.get("/nomina", follow_redirects=False)
    assert r.status_code == 403


def test_no_superadmin_no_puede_login_sin_contexto(client):
    r = client.get("/login")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.post(
        "/login",
        data={
            "email": "utp@pme.cl",
            "password": "admin123",
            "establecimiento_id": "",
            "anio_escolar_id": "",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code == 400
    assert "Debe seleccionar establecimiento y año lectivo" in r.text
    r = client.get("/admin", follow_redirects=False)
    assert r.status_code in (401, 303)
