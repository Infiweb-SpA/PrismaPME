import re
from datetime import date
from pathlib import Path

import pytest

from app.models.core_auth import AnioEscolar, EstadoAnio, Usuario
from app.models.pme import (
    CatalogoBuenaPractica,
    CatalogoEstandar,
    DiaHito,
    PlanLocal,
    PmeAccion,
    PmeEstandarSeleccionado,
    ReunionPlanLocal,
    TallerSalida,
)
from app.seeds.seed_buenas_practicas import (
    cargar_desde_csv,
    seed_buenas_practicas,
)
from app.seeds.seed_estandares import ESTANDARES, seed_estandares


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


def test_catalogos_sembrados_e_idempotentes(db_session):
    assert len(ESTANDARES) == 58
    estandares = db_session.query(CatalogoEstandar).all()
    assert len(estandares) == 58
    assert len({e.dimension for e in estandares}) == 4
    assert len({e.subdimension for e in estandares}) == 12
    assert {e.codigo for e in estandares} >= {"1.1", "1.6", "12.3"}
    assert seed_estandares(db_session) == 0
    assert db_session.query(CatalogoBuenaPractica).count() == 8
    assert seed_buenas_practicas(db_session) == 0


def test_cargar_buenas_practicas_desde_csv(db_session, tmp_path: Path):
    csv_path = tmp_path / "bp.csv"
    csv_path.write_text(
        "codigo,capitulo_dimension,titulo,descripcion,indicadores_observacion\n"
        "BP-99,Gestion,Taller de prueba,Descripcion de prueba,Indicador de prueba\n",
        encoding="utf-8",
    )
    assert cargar_desde_csv(db_session, str(csv_path)) == 1
    bp = db_session.query(CatalogoBuenaPractica).filter_by(codigo="BP-99").first()
    assert bp is not None and bp.titulo == "Taller de prueba"

    malo = tmp_path / "malo.csv"
    malo.write_text("codigo,titulo\nBP-01,Sin columnas\n", encoding="utf-8")
    with pytest.raises(ValueError):
        cargar_desde_csv(db_session, str(malo))


def test_evaluar_redirige_y_seleccion_muestra_58_estandares(client):
    _login(client)
    r = client.get("/evaluar", follow_redirects=False)
    assert r.status_code in (302, 303)
    assert r.headers["location"] == "/evaluar/seleccion"

    r = client.get("/evaluar/seleccion")
    assert r.status_code == 200
    assert "Paso 1: Selección de Estándares" in r.text
    assert "Año del ciclo PME" in r.text
    assert "58 estándares en catálogo" in r.text
    assert r.text.count('name="estandares"') == 58
    for dimension in ["Liderazgo", "Gestión pedagógica", "Formación y convivencia", "Gestión de recursos"]:
        assert dimension in r.text


def test_seleccion_guardar_y_actualizar(client, db_session):
    _login(client)
    estandares = db_session.query(CatalogoEstandar).filter(CatalogoEstandar.codigo.in_(["1.1", "1.2", "2.1"])).all()
    ids = {e.codigo: str(e.id) for e in estandares}
    csrf = _csrf(client, "/evaluar/seleccion")
    r = client.post(
        "/evaluar/seleccion",
        data={
            "csrf_token": csrf,
            "anio_ciclo_pme": "2",
            "estandares": [ids["1.1"], ids["1.2"]],
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    assert r.headers["location"] == "/evaluar/despliegue?guardado=1"

    db_session.expire_all()
    seleccionados = db_session.query(PmeEstandarSeleccionado).all()
    assert len(seleccionados) == 2
    assert {s.estandar.codigo for s in seleccionados} == {"1.1", "1.2"}
    assert all(s.anio_ciclo_pme == 2 for s in seleccionados)

    r = client.get("/evaluar/despliegue?guardado=1")
    assert r.status_code == 200
    assert "Paso 2: Despliegue de Acciones" in r.text
    assert "1.1" in r.text and "1.2" in r.text
    assert "Hitos DIA que miden este estándar" in r.text

    # Actualizar selección: sale 1.1, entra 2.1 y se mantiene 1.2.
    csrf = _csrf(client, "/evaluar/seleccion")
    r = client.post(
        "/evaluar/seleccion",
        data={
            "csrf_token": csrf,
            "anio_ciclo_pme": "3",
            "estandares": [ids["1.2"], ids["2.1"]],
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    db_session.expire_all()
    seleccionados = db_session.query(PmeEstandarSeleccionado).all()
    assert {s.estandar.codigo for s in seleccionados} == {"1.2", "2.1"}
    assert all(s.anio_ciclo_pme == 3 for s in seleccionados)


def test_seleccion_requiere_csrf(client):
    _login(client)
    r = client.post(
        "/evaluar/seleccion",
        data={"csrf_token": "invalido", "anio_ciclo_pme": "1"},
        follow_redirects=False,
    )
    assert r.status_code == 400


def test_acciones_meta_hitos_y_vinculos(client, db_session):
    _login(client)
    estandar = db_session.query(CatalogoEstandar).filter_by(codigo="1.1").first()
    bp = db_session.query(CatalogoBuenaPractica).first()
    bp2 = db_session.query(CatalogoBuenaPractica).offset(1).first()
    utp = db_session.query(Usuario).filter_by(email="utp@pme.cl").first()
    assert estandar is not None and bp is not None and bp2 is not None and utp is not None

    csrf = _csrf(client, "/evaluar/seleccion")
    client.post(
        "/evaluar/seleccion",
        data={"csrf_token": csrf, "anio_ciclo_pme": "1", "estandares": [str(estandar.id)]},
    )
    se = db_session.query(PmeEstandarSeleccionado).first()
    assert se is not None

    # Guardar meta del estándar.
    csrf = _csrf(client, "/evaluar/despliegue")
    r = client.post(
        f"/evaluar/estandares/{se.id}/meta",
        data={
            "csrf_token": csrf,
            "meta_anual": "Meta de prueba",
            "nivel_logro_inicial": "Insuficiente",
            "nivel_logro_final": "Logrado",
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    db_session.expire_all()
    se = db_session.get(PmeEstandarSeleccionado, se.id)
    assert se is not None
    assert se.meta_anual == "Meta de prueba"
    assert se.nivel_logro_inicial == "Insuficiente"
    assert se.nivel_logro_final == "Logrado"

    # Guardar hitos DIA.
    hitos = db_session.query(DiaHito).order_by(DiaHito.numero_hito).all()
    assert [h.numero_hito for h in hitos] == [1, 2, 3]
    csrf = _csrf(client, "/evaluar/despliegue")
    r = client.post(
        f"/evaluar/estandares/{se.id}/hitos",
        data={"csrf_token": csrf, "hitos": [str(hitos[0].id), str(hitos[2].id)]},
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    db_session.expire_all()
    se = db_session.get(PmeEstandarSeleccionado, se.id)
    assert se is not None
    assert sorted(h.numero_hito for h in se.hitos_dia) == [1, 3]

    # Crear acción PME con buena práctica y responsable.
    csrf = _csrf(client, "/evaluar/despliegue")
    r = client.post(
        "/evaluar/acciones",
        data={
            "csrf_token": csrf,
            "estandar_seleccionado_id": str(se.id),
            "nombre": "Acción de lectura",
            "descripcion": "Plan de fomento lector",
            "responsable_id": str(utp.id),
            "fecha_inicio": "2026-03-01",
            "fecha_termino": "2026-06-30",
            "estado": "EN_CURSO",
            "monto_estimado": "150000",
            "financiamiento_sep": "1",
            "buenas_practicas": [str(bp.id)],
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    assert f"#estandar-{se.id}" in r.headers["location"]

    db_session.expire_all()
    accion = db_session.query(PmeAccion).first()
    assert accion is not None
    assert accion.nombre == "Acción de lectura"
    assert accion.responsable_id == utp.id
    assert accion.fecha_inicio == date(2026, 3, 1)
    assert accion.fecha_termino == date(2026, 6, 30)
    assert accion.financiamiento_sep is True
    assert accion.monto_estimado == 150000
    assert accion.estado == "EN_CURSO"
    assert [b.id for b in accion.buenas_practicas] == [bp.id]

    # Editar acción y cambiar buena práctica.
    csrf = _csrf(client, "/evaluar/despliegue")
    r = client.post(
        "/evaluar/acciones",
        data={
            "csrf_token": csrf,
            "estandar_seleccionado_id": str(se.id),
            "accion_id": str(accion.id),
            "nombre": "Acción de lectura actualizada",
            "descripcion": "",
            "responsable_id": "",
            "fecha_inicio": "2026-03-01",
            "fecha_termino": "2026-05-30",
            "estado": "COMPLETADA",
            "monto_estimado": "",
            "buenas_practicas": [str(bp2.id)],
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    db_session.expire_all()
    accion = db_session.get(PmeAccion, accion.id)
    assert accion is not None
    assert accion.nombre == "Acción de lectura actualizada"
    assert accion.estado == "COMPLETADA"
    assert accion.financiamiento_sep is False
    assert accion.monto_estimado is None
    assert [b.id for b in accion.buenas_practicas] == [bp2.id]

    # Taller / salida pedagógica.
    csrf = _csrf(client, "/evaluar/despliegue")
    r = client.post(
        f"/evaluar/acciones/{accion.id}/talleres",
        data={
            "csrf_token": csrf,
            "tipo": "SALIDA_PEDAGOGICA",
            "nombre": "Visita a biblioteca",
            "fecha_inicio": "2026-04-10",
            "fecha_termino": "2026-04-10",
            "docente_id": str(utp.id),
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    assert db_session.query(TallerSalida).count() == 1

    # Plan local y reunión.
    csrf = _csrf(client, "/evaluar/despliegue")
    r = client.post(
        f"/evaluar/acciones/{accion.id}/planes",
        data={"csrf_token": csrf, "nombre": "Plan Lector", "descripcion": "Plan de lectura"},
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    plan = db_session.query(PlanLocal).first()
    assert plan is not None and plan.pme_accion_id == accion.id

    csrf = _csrf(client, "/evaluar/despliegue")
    r = client.post(
        f"/evaluar/planes/{plan.id}/reuniones",
        data={
            "csrf_token": csrf,
            "fecha": "2026-04-08",
            "hora_inicio": "15:00",
            "hora_termino": "16:00",
            "lugar": "Biblioteca",
            "temario": "Avance plan lector",
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    reunion = db_session.query(ReunionPlanLocal).first()
    assert reunion is not None and reunion.fecha == date(2026, 4, 8)

    # No se puede desmarcar un estándar con acciones.
    csrf = _csrf(client, "/evaluar/seleccion")
    r = client.post(
        "/evaluar/seleccion",
        data={"csrf_token": csrf, "anio_ciclo_pme": "1"},
        follow_redirects=False,
    )
    assert r.status_code == 400
    assert "No se puede desmarcar" in r.text


def test_validaciones_de_acciones_y_vinculos(client, db_session):
    _login(client)
    estandar = db_session.query(CatalogoEstandar).filter_by(codigo="1.1").first()
    assert estandar is not None
    csrf = _csrf(client, "/evaluar/seleccion")
    client.post(
        "/evaluar/seleccion",
        data={"csrf_token": csrf, "anio_ciclo_pme": "1", "estandares": [str(estandar.id)]},
    )
    se = db_session.query(PmeEstandarSeleccionado).first()
    assert se is not None

    csrf = _csrf(client, "/evaluar/despliegue")

    def _post_accion(**overrides):
        data = {
            "csrf_token": csrf,
            "estandar_seleccionado_id": str(se.id),
            "nombre": "Acción válida",
        }
        data.update(overrides)
        return client.post("/evaluar/acciones", data=data, follow_redirects=False)

    r = _post_accion(nombre="")
    assert r.status_code == 400 and "nombre de la acción es obligatorio" in r.text
    r = _post_accion(fecha_inicio="2026-06-01", fecha_termino="2026-05-01")
    assert r.status_code == 400 and "fecha de término" in r.text
    r = _post_accion(fecha_inicio="fecha-mala")
    assert r.status_code == 400 and "Fecha inválida" in r.text
    r = _post_accion(monto_estimado="abc")
    assert r.status_code == 400 and "Número inválido" in r.text
    r = _post_accion(monto_estimado="-5")
    assert r.status_code == 400 and "negativo" in r.text
    r = _post_accion(estado="NO_EXISTE")
    assert r.status_code == 400 and "Estado de acción inválido" in r.text
    r = _post_accion(responsable_id="9999")
    assert r.status_code == 400 and "no pertenece al establecimiento" in r.text
    r = _post_accion(estandar_seleccionado_id="abc")
    assert r.status_code == 400 and "Estándar seleccionado inválido" in r.text
    r = _post_accion(estandar_seleccionado_id="9999")
    assert r.status_code == 404

    # Crear acción válida para probar validaciones de taller/plan/reunión.
    r = _post_accion()
    assert r.status_code in (302, 303)
    accion = db_session.query(PmeAccion).first()
    assert accion is not None

    csrf = _csrf(client, "/evaluar/despliegue")
    r = client.post(
        f"/evaluar/acciones/{accion.id}/talleres",
        data={"csrf_token": csrf, "tipo": "OTRO", "nombre": "X"},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "Tipo de taller/salida inválido" in r.text
    r = client.post(
        f"/evaluar/acciones/{accion.id}/talleres",
        data={"csrf_token": csrf, "tipo": "TALLER", "nombre": ""},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "nombre del taller" in r.text
    r = client.post(
        f"/evaluar/acciones/{accion.id}/talleres",
        data={
            "csrf_token": csrf,
            "tipo": "TALLER",
            "nombre": "Taller inválido",
            "fecha_inicio": "2026-06-01",
            "fecha_termino": "2026-05-01",
        },
        follow_redirects=False,
    )
    assert r.status_code == 400 and "fecha de término" in r.text
    r = client.post(
        f"/evaluar/acciones/{accion.id}/talleres",
        data={"csrf_token": csrf, "tipo": "TALLER", "nombre": "Taller", "curso_id": "9999"},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "Curso inválido" in r.text
    r = client.post(
        f"/evaluar/acciones/{accion.id}/talleres",
        data={"csrf_token": csrf, "tipo": "TALLER", "nombre": "Taller", "docente_id": "9999"},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "Docente inválido" in r.text

    r = client.post(
        f"/evaluar/acciones/{accion.id}/planes",
        data={"csrf_token": csrf, "nombre": ""},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "nombre del plan local es obligatorio" in r.text
    r = client.post(
        f"/evaluar/acciones/{accion.id}/planes",
        data={"csrf_token": csrf, "nombre": "Plan prueba"},
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    plan = db_session.query(PlanLocal).first()
    assert plan is not None

    csrf = _csrf(client, "/evaluar/despliegue")
    r = client.post(
        f"/evaluar/planes/{plan.id}/reuniones",
        data={"csrf_token": csrf, "fecha": ""},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "fecha de la reunión es obligatoria" in r.text
    r = client.post(
        f"/evaluar/planes/{plan.id}/reuniones",
        data={"csrf_token": csrf, "fecha": "mala"},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "Fecha inválida" in r.text
    r = client.post(
        "/evaluar/planes/9999/reuniones",
        data={"csrf_token": csrf, "fecha": "2026-04-08"},
        follow_redirects=False,
    )
    assert r.status_code == 404


def test_evaluar_solo_lectura_y_ano_cerrado(client, db_session):
    # Docente tiene EVALUAR_PME nivel 1 (solo lectura).
    _login(client, "docente@pme.cl")
    r = client.get("/evaluar/seleccion")
    assert r.status_code == 200
    assert "Modo solo lectura" in r.text
    assert "Siguiente: Despliegue de Acciones" not in r.text
    r = client.get("/evaluar/despliegue")
    assert r.status_code == 200
    assert "No hay estándares seleccionados" in r.text

    csrf = _csrf(client, "/evaluar/seleccion")
    r = client.post(
        "/evaluar/seleccion",
        data={"csrf_token": csrf, "anio_ciclo_pme": "1"},
        follow_redirects=False,
    )
    assert r.status_code == 403


def test_evaluar_ano_cerrado_degrada_a_solo_lectura(client, db_session):
    anio = db_session.get(AnioEscolar, 1)
    assert anio is not None
    anio.estado = EstadoAnio.CERRADO
    db_session.commit()
    _login(client, "utp@pme.cl")
    r = client.get("/evaluar/seleccion")
    assert r.status_code == 200
    assert "Modo solo lectura" in r.text
    csrf = _csrf(client, "/evaluar/seleccion")
    r = client.post(
        "/evaluar/seleccion",
        data={"csrf_token": csrf, "anio_ciclo_pme": "1"},
        follow_redirects=False,
    )
    assert r.status_code == 403
