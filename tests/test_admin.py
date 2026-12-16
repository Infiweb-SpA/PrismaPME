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


def get_csrf(client, path):
    r = client.get(path)
    m = re.search(r'name="csrf_token" value="([^"]+)"', r.text)
    return m.group(1) if m else ""


def test_admin_dashboard(client):
    login(client)
    r = client.get("/admin")
    assert r.status_code == 200


def test_establecimientos_crud(client):
    login(client)
    r = client.get("/admin/establecimientos")
    assert r.status_code == 200
    r = client.get("/admin/establecimientos/nuevo")
    assert r.status_code == 200
    csrf = get_csrf(client, "/admin/establecimientos/nuevo")
    r = client.post(
        "/admin/establecimientos",
        data={
            "rbd": "999",
            "rut_base": "76123456",
            "nombre": "Nuevo",
            "sostenedor": "",
            "estado": "ACTIVO",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    r = client.get("/admin/establecimientos")
    assert r.status_code == 200
    assert "76123456" in r.text
    assert "Volver" in r.text
    r = client.get("/admin/establecimientos/nuevo")
    assert r.status_code == 200
    assert "RUT Base" in r.text
    r = client.get("/admin/establecimientos/2/editar")
    assert r.status_code == 200
    assert 'value="76123456"' in r.text
    csrf = get_csrf(client, "/admin/establecimientos/2/editar")
    r = client.post(
        "/admin/establecimientos/2",
        data={
            "rbd": "999",
            "rut_base": "76543210",
            "nombre": "Editado",
            "sostenedor": "",
            "estado": "ACTIVO",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    r = client.get("/admin/establecimientos")
    assert "76543210" in r.text


def test_anios_list_create(client):
    login(client)
    r = client.get("/admin/anios")
    assert r.status_code == 200
    csrf = get_csrf(client, "/admin/anios")
    r = client.post(
        "/admin/anios",
        data={
            "establecimiento_id": "1",
            "anio": "2027",
            "estado": "PLANIFICACION",
            "duracion_ciclo_pme": "4",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)


def test_roles_and_matriz(client):
    login(client)
    r = client.get("/admin/roles")
    assert r.status_code == 200
    r = client.get("/admin/roles/nuevo")
    assert r.status_code == 200
    csrf = get_csrf(client, "/admin/roles/nuevo")
    r = client.post(
        "/admin/roles",
        data={"nombre": "Rol Test", "descripcion": "", "csrf_token": csrf},
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    r = client.get("/admin/roles/2/matriz")
    assert r.status_code == 200
    csrf = get_csrf(client, "/admin/roles/2/matriz")
    r = client.post(
        "/admin/roles/2/matriz",
        data={"csrf_token": csrf, "nivel_1": "1"},
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    assert "guardado=1" in r.headers["location"]
    r = client.get(r.headers["location"])
    assert r.status_code == 200
    assert "guardada correctamente" in r.text


def test_usuarios_create(client):
    login(client)
    r = client.get("/admin/usuarios")
    assert r.status_code == 200
    r = client.get("/admin/usuarios/nuevo")
    assert r.status_code == 200
    csrf = get_csrf(client, "/admin/usuarios/nuevo")
    r = client.post(
        "/admin/usuarios",
        data={
            "nombre": "Docente Demo",
            "email": "docente@demo.cl",
            "password": "Pass1234!",
            "establecimiento_id": "1",
            "rol_id": "5",
            "activo": "1",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)


def test_matriz_permisos_por_establecimiento(client, db_session):
    from app.models.core_auth import (
        Establecimiento,
        ModuloSistema,
        Rol,
        RolModuloPermiso,
    )

    login(client)
    csrf = get_csrf(client, "/admin/establecimientos/nuevo")
    r = client.post(
        "/admin/establecimientos",
        data={
            "rbd": "777",
            "rut_base": "",
            "nombre": "Colegio Dos",
            "sostenedor": "",
            "estado": "ACTIVO",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)

    db_session.expire_all()
    est2 = db_session.query(Establecimiento).filter(Establecimiento.rbd == "777").first()
    assert est2 is not None
    rol_utp = db_session.query(Rol).filter(Rol.nombre == "UTP").first()
    modulo_nomina = db_session.query(ModuloSistema).filter(ModuloSistema.codigo == "NOMINA").first()
    assert rol_utp is not None and modulo_nomina is not None

    r = client.get(f"/admin/roles/{rol_utp.id}/matriz?establecimiento_id={est2.id}")
    assert r.status_code == 200
    assert "Colegio Dos" in r.text

    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    data = {"csrf_token": csrf, "establecimiento_id": str(est2.id)}
    for modulo in db_session.query(ModuloSistema).all():
        data[f"nivel_{modulo.id}"] = "0"
    data[f"nivel_{modulo_nomina.id}"] = "1"
    r = client.post(f"/admin/roles/{rol_utp.id}/matriz", data=data, follow_redirects=False)
    assert r.status_code in (302, 303)
    assert f"establecimiento_id={est2.id}" in r.headers["location"]

    db_session.expire_all()
    perm_est1 = (
        db_session.query(RolModuloPermiso)
        .filter_by(rol_id=rol_utp.id, establecimiento_id=1, modulo_id=modulo_nomina.id)
        .first()
    )
    perm_est2 = (
        db_session.query(RolModuloPermiso)
        .filter_by(rol_id=rol_utp.id, establecimiento_id=est2.id, modulo_id=modulo_nomina.id)
        .first()
    )
    assert perm_est1 is not None and perm_est1.nivel == 2
    assert perm_est2 is not None and perm_est2.nivel == 1


def test_usuarios_listado_filtros_dinamicos_y_paginacion(client, db_session):
    from app.models.core_auth import (
        Establecimiento,
        Rol,
        Usuario,
        UsuarioEstablecimientoRol,
    )

    login(client)
    est2 = Establecimiento(rbd="888", nombre="Colegio Filtro", estado="ACTIVO")
    db_session.add(est2)
    db_session.flush()
    rol_utp = db_session.query(Rol).filter(Rol.nombre == "UTP").first()
    assert rol_utp is not None
    for i in range(1, 13):
        usuario = Usuario(
            nombre=f"Usuario Extra {i:02d}",
            email=f"extra{i:02d}@pme.cl",
            password_hash="x",
            activo=True,
        )
        db_session.add(usuario)
        db_session.flush()
        db_session.add(
            UsuarioEstablecimientoRol(
                usuario_id=usuario.id,
                establecimiento_id=1 if i <= 6 else est2.id,
                rol_id=rol_utp.id,
            )
        )
    db_session.commit()

    r = client.get("/admin/usuarios")
    assert r.status_code == 200
    assert "Establecimiento al que pertenece" in r.text
    assert "Mostrando 1–10 de " in r.text
    assert "usuarios-filtros" in r.text

    r = client.get("/admin/usuarios", params={"q": "Extra"})
    assert "Mostrando 1–10 de 12 usuarios" in r.text
    assert "Usuario Extra 01" in r.text
    assert "Usuario Extra 12" not in r.text
    assert "page=2" in r.text
    assert "q=Extra" in r.text

    r = client.get("/admin/usuarios", params={"q": "Extra", "page": 2})
    assert "Mostrando 11–12 de 12 usuarios" in r.text
    assert "Usuario Extra 11" in r.text
    assert "Usuario Extra 12" in r.text

    r = client.get("/admin/usuarios", params={"establecimiento_id": str(est2.id)})
    assert "Mostrando 1–6 de 6 usuarios" in r.text
    assert "Usuario Extra 07" in r.text
    assert "Usuario Extra 01" not in r.text

    r = client.get(
        "/admin/usuarios",
        params={"q": "extra12", "establecimiento_id": str(est2.id)},
    )
    assert "Mostrando 1–1 de 1 usuarios" in r.text
    assert "extra12@pme.cl" in r.text

    r = client.get("/admin/usuarios", params={"q": "noexiste"})
    assert "No se encontraron usuarios" in r.text

    r = client.get(
        "/admin/usuarios",
        params={"q": "", "establecimiento_id": "", "page": ""},
    )
    assert r.status_code == 200
    assert "Establecimiento al que pertenece" in r.text
