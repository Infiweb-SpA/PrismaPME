import re


def _login(client):
    r = client.get("/login")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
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


def _csrf(client, path):
    r = client.get(path)
    return re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)


def test_login_generates_audit_event_and_logs_page(client):
    _login(client)
    r = client.get("/admin/logs")
    assert r.status_code == 200
    for texto in [
        "Usuario",
        "Establecimiento al que pertenece",
        "Módulo al que accedió",
        "Nivel de permiso",
        "Hora y fecha de acceso",
        "Acción realizada",
        "Descargar reporte",
        "Volver",
        "INGRESÓ",
    ]:
        assert texto in r.text

    r = client.get("/admin")
    assert "/admin/logs" in r.text


def test_admin_create_establishment_logs_action(client):
    _login(client)
    csrf = _csrf(client, "/admin/establecimientos/nuevo")
    r = client.post(
        "/admin/establecimientos",
        data={
            "rbd": "555",
            "rut_base": "76111111",
            "nombre": "Colegio Log",
            "sostenedor": "",
            "estado": "ACTIVO",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    r = client.get("/admin/logs")
    assert "Colegio Log" in r.text
    assert "CREÓ" in r.text
    assert "Accesos y Roles" in r.text


def test_export_logs_csv_registers_download(client):
    _login(client)
    r = client.get("/admin/logs/export")
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]
    assert "attachment" in r.headers["content-disposition"]
    assert "Usuario,Establecimiento,Módulo" in r.text
    assert "INGRESÓ" in r.text

    r = client.get("/admin/logs")
    assert "DESCARGÓ" in r.text


def test_logs_page_requires_permission(client):
    r = client.get("/admin/logs", follow_redirects=False)
    assert r.status_code == 401