import re

from app.models.core_auth import AnioEscolar, EstadoAnio


def login(client, email="admin@pme.cl", password="admin123"):
    r = client.get("/login")
    m = re.search(r'name="csrf_token" value="([^"]+)"', r.text)
    csrf = m.group(1)
    client.post(
        "/login",
        data={
            "email": email,
            "password": password,
            "establecimiento_id": "1",
            "anio_escolar_id": "1",
            "csrf_token": csrf,
        },
    )


def test_admin_requires_auth(client):
    r = client.get("/admin", follow_redirects=False)
    assert r.status_code == 401


def test_admin_accessible_by_superadmin(client):
    login(client)
    r = client.get("/admin")
    assert r.status_code == 200


def test_year_closed_degrades_write(client, db_session):
    # set anio to CERRADO
    anio = db_session.get(AnioEscolar, 1)
    anio.estado = EstadoAnio.CERRADO
    db_session.commit()

    login(client)
    # get csrf
    r = client.get("/admin/establecimientos")
    m = re.search(r'name="csrf_token" value="([^"]+)"', r.text)
    csrf = m.group(1) if m else ""
    r = client.post(
        "/admin/establecimientos",
        data={
            "rbd": "999",
            "nombre": "X",
            "sostenedor": "",
            "estado": "ACTIVO",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code == 403


def test_superadmin_level_zero_operational_not_routed(client):
    # /nomina not implemented yet -> 404, but ensure no crash
    login(client)
    r = client.get("/nomina")
    assert r.status_code in (403, 404)
