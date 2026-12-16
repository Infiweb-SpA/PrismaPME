import re

from starlette.requests import Request

import app.core.session as session_mod


def _login(client, monkeypatch, base=1_000_000):
    now = [base]
    monkeypatch.setattr(session_mod, "_now", lambda: now[0])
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
    return now


def test_session_expires_after_30_minutes_inactivity(client, monkeypatch):
    now = _login(client, monkeypatch)
    now[0] += 30 * 60
    r = client.get("/admin", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "/login?expirada=1"
    # La sesion ya fue limpiada: la siguiente peticion protegida no esta autenticada.
    r = client.get("/admin", follow_redirects=False)
    assert r.status_code == 401


def test_session_activity_slides_timeout(client, monkeypatch):
    now = _login(client, monkeypatch)
    # Actividad a los 20 minutos: renueva el contador.
    now[0] += 20 * 60
    assert client.get("/admin", follow_redirects=False).status_code == 200
    # 20 minutos despues de la ultima actividad (40 totales): sigue vigente.
    now[0] += 20 * 60
    assert client.get("/admin", follow_redirects=False).status_code == 200
    # 29 minutos despues de la ultima actividad: sigue vigente.
    now[0] += 29 * 60
    assert client.get("/admin", follow_redirects=False).status_code == 200
    # Al superar 30 minutos sin actividad: caduca.
    now[0] += 30 * 60
    r = client.get("/admin", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "/login?expirada=1"


def test_expired_session_on_home_redirects_and_message(client, monkeypatch):
    now = _login(client, monkeypatch)
    now[0] += 31 * 60
    r = client.get("/", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "/login?expirada=1"
    r = client.get("/login?expirada=1")
    assert r.status_code == 200
    assert "caducado por inactividad" in r.text


def test_expired_session_api_returns_401_json(client, monkeypatch):
    now = _login(client, monkeypatch)
    now[0] += 31 * 60
    r = client.get("/api/ping")
    assert r.status_code == 401
    assert "expirada" in r.json()["detail"].lower()


def test_session_helper_legacy_and_invalid_values(monkeypatch):
    monkeypatch.setattr(session_mod, "_now", lambda: 500)
    scope = {"type": "http", "headers": [], "session": {"user_id": 1}}
    req = Request(scope)
    assert session_mod.enforce_idle_timeout(req) is False
    assert req.session["last_activity"] == 500

    scope2 = {"type": "http", "headers": [], "session": {"user_id": 1, "last_activity": "bad"}}
    req2 = Request(scope2)
    assert session_mod.enforce_idle_timeout(req2) is True
    assert req2.session.get("user_id") is None

    scope3 = {"type": "http", "headers": [], "session": {}}
    assert session_mod.enforce_idle_timeout(Request(scope3)) is False