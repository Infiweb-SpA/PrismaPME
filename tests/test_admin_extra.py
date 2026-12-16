import re


def login(client):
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


def test_admin_invalid_csrf_create(client):
    login(client)
    r = client.post(
        "/admin/establecimientos",
        data={"rbd": "1", "nombre": "X", "csrf_token": "bad"},
        follow_redirects=False,
    )
    assert r.status_code == 400


def test_admin_edit_404(client):
    login(client)
    r = client.get("/admin/establecimientos/9999/editar", follow_redirects=False)
    assert r.status_code == 404


def test_admin_update_invalid_csrf(client):
    login(client)
    r = client.post(
        "/admin/establecimientos/1",
        data={"rbd": "1", "nombre": "X", "csrf_token": "bad"},
        follow_redirects=False,
    )
    assert r.status_code == 400


def test_admin_update_404(client):
    login(client)
    r = client.post(
        "/admin/establecimientos/9999",
        data={"rbd": "1", "nombre": "X", "csrf_token": "x"},
        follow_redirects=False,
    )
    # csrf invalid first -> 400; to hit 404 need valid csrf but nonexistent id
    # get valid csrf
    r = client.get("/admin/anios")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.post(
        "/admin/establecimientos/9999",
        data={"rbd": "1", "nombre": "X", "csrf_token": csrf},
        follow_redirects=False,
    )
    assert r.status_code == 404


def test_admin_anio_invalid_csrf(client):
    login(client)
    r = client.post(
        "/admin/anios",
        data={"establecimiento_id": "1", "anio": "2028", "csrf_token": "bad"},
        follow_redirects=False,
    )
    assert r.status_code == 400


def test_admin_role_invalid_csrf(client):
    login(client)
    r = client.post("/admin/roles", data={"nombre": "X", "csrf_token": "bad"}, follow_redirects=False)
    assert r.status_code == 400


def test_admin_matriz_404(client):
    login(client)
    r = client.get("/admin/anios")
    re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.get("/admin/roles/9999/matriz", follow_redirects=False)
    assert r.status_code == 404


def test_admin_matriz_invalid_csrf(client):
    login(client)
    r = client.get("/admin/anios")
    re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.post("/admin/roles/1/matriz", data={"csrf_token": "bad"}, follow_redirects=False)
    assert r.status_code == 400


def test_admin_matriz_invalid_nivel(client):
    login(client)
    r = client.get("/admin/roles/1/matriz")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.post("/admin/roles/1/matriz", data={"csrf_token": csrf, "nivel_1": "9"}, follow_redirects=False)
    assert r.status_code in (302, 303)


def test_admin_matriz_404_save(client):
    login(client)
    r = client.get("/admin/anios")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.post("/admin/roles/9999/matriz", data={"csrf_token": csrf}, follow_redirects=False)
    assert r.status_code == 404


def test_admin_matriz_invalid_int(client):
    login(client)
    r = client.get("/admin/roles/1/matriz")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.post("/admin/roles/1/matriz", data={"csrf_token": csrf, "nivel_1": "abc"}, follow_redirects=False)
    assert r.status_code in (302, 303)


def test_admin_user_invalid_csrf(client):
    login(client)
    r = client.post(
        "/admin/usuarios",
        data={
            "nombre": "X",
            "email": "x@x.cl",
            "password": "p",
            "establecimiento_id": "1",
            "rol_id": "1",
            "csrf_token": "bad",
        },
        follow_redirects=False,
    )
    assert r.status_code == 400
