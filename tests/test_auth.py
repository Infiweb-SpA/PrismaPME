import re


def get_csrf(client):
    r = client.get("/login")
    m = re.search(r'name="csrf_token" value="([^"]+)"', r.text)
    return m.group(1) if m else ""


def test_login_page(client):
    r = client.get("/login")
    assert r.status_code == 200
    assert "Prisma PME" in r.text


def test_login_success(client):
    csrf = get_csrf(client)
    r = client.post(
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
    assert r.status_code in (302, 303)
    assert r.headers["location"] == "/"


def test_login_invalid_password(client):
    csrf = get_csrf(client)
    r = client.post(
        "/login",
        data={
            "email": "admin@pme.cl",
            "password": "wrong",
            "establecimiento_id": "1",
            "anio_escolar_id": "1",
            "csrf_token": csrf,
        },
    )
    assert r.status_code == 401


def test_login_invalid_csrf(client):
    r = client.post(
        "/login",
        data={
            "email": "admin@pme.cl",
            "password": "admin123",
            "establecimiento_id": "1",
            "anio_escolar_id": "1",
            "csrf_token": "bad",
        },
    )
    assert r.status_code == 400


def test_home_sin_sesion_redirige_a_login(client):
    r = client.get("/", follow_redirects=False)
    assert r.status_code in (302, 303)
    assert r.headers["location"] == "/login"


def test_logout(client):
    csrf = get_csrf(client)
    client.post(
        "/login",
        data={
            "email": "admin@pme.cl",
            "password": "admin123",
            "establecimiento_id": "1",
            "anio_escolar_id": "1",
            "csrf_token": csrf,
        },
    )
    r = client.get("/logout", follow_redirects=False)
    assert r.status_code in (302, 303)
