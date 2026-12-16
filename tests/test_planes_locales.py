import re
from datetime import date

from app.models.core_auth import Usuario
from app.models.planes_locales import ReunionAsistente
from app.models.pme import (
    CatalogoEstandar,
    PlanLocal,
    PmeAccion,
    PmeEstandarSeleccionado,
    ReunionPlanLocal,
)
from app.services.planes_locales_service import validar_dia_reunion
from app.services.report_service import generar_acta_pdf, numero_acta


def _login(client, email: str = "utp@pme.cl"):
    r = client.get("/login")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    r = client.post(
        "/login",
        data={
            "email": email,
            "password": "admin123",
            "establecimiento_id": "1",
            "anio_escolar_id": "1",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)


def _csrf(client, path: str) -> str:
    r = client.get(path)
    return re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)


def _crear_accion(db_session) -> PmeAccion:
    estandar = db_session.query(CatalogoEstandar).filter_by(codigo="1.1").first()
    seleccion = PmeEstandarSeleccionado(
        establecimiento_id=1,
        anio_escolar_id=1,
        anio_ciclo_pme=1,
        estandar_id=estandar.id,
    )
    db_session.add(seleccion)
    db_session.flush()
    accion = PmeAccion(estandar_seleccionado_id=seleccion.id, nombre="Acción Plan Local", estado="EN_CURSO")
    db_session.add(accion)
    db_session.commit()
    return accion


def test_planes_locales_flujo_completo_reunion_asistentes_firmas_y_acta(client, db_session):
    _login(client)
    accion = _crear_accion(db_session)
    utp = db_session.query(Usuario).filter_by(email="utp@pme.cl").first()

    r = client.get("/planes-locales")
    assert r.status_code == 200
    assert "Planes Locales y Actas" in r.text
    assert "Aún no hay planes locales" in r.text

    csrf = _csrf(client, "/planes-locales")
    r = client.post(
        "/planes-locales",
        data={
            "csrf_token": csrf,
            "nombre": "Plan Lector",
            "descripcion": "Fomento lector",
            "pme_accion_id": str(accion.id),
            "vinculo_plan_estrategico": "Objetivo estratégico 2",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    plan = db_session.query(PlanLocal).first()
    assert plan is not None
    assert plan.nombre == "Plan Lector"
    assert plan.vinculo_plan_estrategico == "Objetivo estratégico 2"
    assert plan.pme_accion_id == accion.id
    assert r.headers["location"] == f"/planes-locales/{plan.id}?guardado=1"

    r = client.get(f"/planes-locales/{plan.id}")
    assert r.status_code == 200
    assert "Plan Lector" in r.text
    assert "aún no tiene reuniones agendadas" in r.text

    csrf = _csrf(client, f"/planes-locales/{plan.id}")
    r = client.post(
        f"/planes-locales/{plan.id}/reuniones",
        data={
            "csrf_token": csrf,
            "fecha": "2026-04-08",
            "hora_inicio": "15:00",
            "hora_termino": "16:00",
            "lugar": "Biblioteca",
            "temario": "Avance plan lector",
            "acuerdos": "Continuar con lecturas semanales",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    reunion = db_session.query(ReunionPlanLocal).first()
    assert reunion is not None
    assert reunion.fecha == date(2026, 4, 8)
    assert reunion.hora_inicio == "15:00"
    assert reunion.lugar == "Biblioteca"
    assert f"#reunion-{reunion.id}" in r.headers["location"]

    # Asistente usuario firmado al agregar.
    csrf = _csrf(client, f"/planes-locales/{plan.id}")
    r = client.post(
        f"/planes-locales/reuniones/{reunion.id}/asistentes",
        data={
            "csrf_token": csrf,
            "usuario_id": str(utp.id),
            "cargo": "Coordinadora UTP",
            "firmo_asistencia": "1",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    asistente = db_session.query(ReunionAsistente).first()
    assert asistente is not None
    assert asistente.usuario_id == utp.id
    assert asistente.firmo_asistencia is True
    assert asistente.fecha_firma is not None
    assert asistente.nombre == "UTP Demo"

    # Asistente externo sin firma y luego firma.
    csrf = _csrf(client, f"/planes-locales/{plan.id}")
    r = client.post(
        f"/planes-locales/reuniones/{reunion.id}/asistentes",
        data={
            "csrf_token": csrf,
            "nombre_externo": "Apoderado Juan",
            "cargo": "Apoderado",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    db_session.expire_all()
    externo = db_session.query(ReunionAsistente).filter_by(nombre_externo="Apoderado Juan").first()
    assert externo is not None
    assert externo.firmo_asistencia is False
    assert externo.fecha_firma is None
    assert externo.nombre == "Apoderado Juan"

    csrf = _csrf(client, f"/planes-locales/{plan.id}")
    r = client.post(
        f"/planes-locales/asistentes/{externo.id}/firmar",
        data={"csrf_token": csrf},
        follow_redirects=False,
    )
    assert r.status_code == 303
    db_session.expire_all()
    externo = db_session.get(ReunionAsistente, externo.id)
    assert externo is not None and externo.firmo_asistencia is True
    assert externo.fecha_firma is not None

    # Volver a firmar no falla.
    csrf = _csrf(client, f"/planes-locales/{plan.id}")
    r = client.post(
        f"/planes-locales/asistentes/{externo.id}/firmar",
        data={"csrf_token": csrf},
        follow_redirects=False,
    )
    assert r.status_code == 303

    r = client.get(f"/planes-locales/reuniones/{reunion.id}/acta")
    assert r.status_code == 200
    assert "Acta de Reunión ACTA-2026-" in r.text
    assert "Plan Lector" in r.text
    assert "Objetivo estratégico 2" in r.text
    assert "UTP Demo" in r.text
    assert "Apoderado Juan" in r.text
    assert "Continuar con lecturas semanales" in r.text

    r = client.get(f"/planes-locales/reuniones/{reunion.id}/acta.pdf")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF")
    assert "attachment; filename=" in r.headers["content-disposition"]

    r = client.get(f"/planes-locales/{plan.id}")
    assert "Plan Lector" in r.text
    assert "Apoderado Juan" in r.text
    r = client.get("/planes-locales")
    assert "Plan Lector" in r.text
    assert "Objetivo estratégico 2" in r.text

    for url in (
        "/planes-locales/9999",
        "/planes-locales/reuniones/9999/acta",
        "/planes-locales/reuniones/9999/acta.pdf",
    ):
        assert client.get(url).status_code == 404


def test_planes_locales_validaciones_formularios(client, db_session):
    _login(client)
    accion = _crear_accion(db_session)
    utp = db_session.query(Usuario).filter_by(email="utp@pme.cl").first()

    csrf = _csrf(client, "/planes-locales")

    def _post_plan(**overrides):
        data = {"csrf_token": csrf, "nombre": "Plan de prueba"}
        data.update(overrides)
        return client.post("/planes-locales", data=data, follow_redirects=False)

    r = _post_plan(nombre="")
    assert r.status_code == 400 and "nombre del plan local es obligatorio" in r.text
    r = _post_plan(pme_accion_id="abc")
    assert r.status_code == 400 and "Acción PME inválida" in r.text
    r = _post_plan(pme_accion_id="9999")
    assert r.status_code == 400 and "no pertenece al contexto" in r.text
    r = _post_plan(pme_accion_id=str(accion.id))
    assert r.status_code == 303
    plan = db_session.query(PlanLocal).first()
    assert plan is not None

    # Crear plan sin acción PME ni vínculo (campos opcionales).
    csrf = _csrf(client, "/planes-locales")
    r = _post_plan(nombre="Plan sin acción", pme_accion_id="")
    assert r.status_code == 303
    assert db_session.query(PlanLocal).count() == 2

    csrf = _csrf(client, f"/planes-locales/{plan.id}")

    def _post_reunion(**overrides):
        data = {"csrf_token": csrf, "fecha": "2026-04-08"}
        data.update(overrides)
        return client.post(f"/planes-locales/{plan.id}/reuniones", data=data, follow_redirects=False)

    r = _post_reunion(fecha="")
    assert r.status_code == 400 and "fecha de la reunión es obligatoria" in r.text
    r = _post_reunion(fecha="mala")
    assert r.status_code == 400 and "Fecha inválida" in r.text
    r = _post_reunion(fecha="2026-04-09")
    assert r.status_code == 400 and "día miércoles" in r.text
    r = _post_reunion(hora_inicio="25:00")
    assert r.status_code == 400 and "Hora inválida" in r.text
    r = _post_reunion(hora_inicio="15:00", hora_termino="14:00")
    assert r.status_code == 400 and "hora de término" in r.text
    r = _post_reunion()
    assert r.status_code == 303
    reunion = db_session.query(ReunionPlanLocal).first()
    assert reunion is not None
    assert reunion.hora_inicio is None and reunion.lugar is None

    csrf = _csrf(client, f"/planes-locales/{plan.id}")
    r = client.post(
        "/planes-locales/9999/reuniones",
        data={"csrf_token": csrf, "fecha": "2026-04-08"},
        follow_redirects=False,
    )
    assert r.status_code == 404

    def _post_asistente(**overrides):
        data = {"csrf_token": csrf}
        data.update(overrides)
        return client.post(f"/planes-locales/reuniones/{reunion.id}/asistentes", data=data, follow_redirects=False)

    r = _post_asistente()
    assert r.status_code == 400 and "Debe seleccionar un usuario o indicar" in r.text
    r = _post_asistente(usuario_id="abc")
    assert r.status_code == 400 and "Usuario inválido" in r.text
    r = _post_asistente(usuario_id="9999")
    assert r.status_code == 400 and "no pertenece al establecimiento" in r.text
    r = _post_asistente(usuario_id=str(utp.id))
    assert r.status_code == 303
    csrf = _csrf(client, f"/planes-locales/{plan.id}")
    r = _post_asistente(usuario_id=str(utp.id))
    assert r.status_code == 400 and "ya está registrado como asistente" in r.text
    r = client.post(
        "/planes-locales/reuniones/9999/asistentes",
        data={"csrf_token": csrf, "nombre_externo": "X"},
        follow_redirects=False,
    )
    assert r.status_code == 404

    csrf = _csrf(client, f"/planes-locales/{plan.id}")
    r = client.post(
        "/planes-locales/asistentes/9999/firmar",
        data={"csrf_token": csrf},
        follow_redirects=False,
    )
    assert r.status_code == 404

    # El servicio permite flexibilizar la regla de miércoles con parámetro explícito.
    validar_dia_reunion(date(2026, 4, 9), solo_miercoles=False)


def test_planes_locales_solo_lectura_y_csrf(client, db_session):
    # Sostenedor: PLANES_LOCALES nivel 1 (solo lectura).
    _login(client, "sostenedor@pme.cl")
    r = client.get("/planes-locales")
    assert r.status_code == 200
    assert "Nuevo plan local" not in r.text
    r = client.post(
        "/planes-locales",
        data={"csrf_token": "invalido", "nombre": "No permitido"},
        follow_redirects=False,
    )
    assert r.status_code == 403
    r = client.post(
        "/planes-locales",
        data={"csrf_token": "invalido", "nombre": "No permitido"},
        follow_redirects=False,
    )
    assert r.status_code == 403

    # UTP puede escribir, pero con CSRF inválido recibe 400.
    _login(client)
    r = client.post("/planes-locales", data={"csrf_token": "invalido", "nombre": "X"}, follow_redirects=False)
    assert r.status_code == 400


def test_generar_acta_pdf_minima_sin_asistentes():
    assert numero_acta(5, None) == "ACTA-S/A-0005"
    contenido = generar_acta_pdf(
        numero="ACTA-S/A-0005",
        establecimiento_nombre="Liceo <Demo>",
        anio_escolar=None,
        plan_nombre="Plan Simple",
        plan_vinculo=None,
        fecha="08/04/2026",
        hora_inicio=None,
        hora_termino=None,
        lugar=None,
        temario=None,
        acuerdos=None,
        asistentes=[],
    )
    assert contenido.startswith(b"%PDF")
