import re
from datetime import date
from pathlib import Path

import pytest

from app.models.core_auth import AnioEscolar, EstadoAnio, Usuario
from app.models.dia import DiaEvaluacion
from app.models.nomina import Curso
from app.models.pme import (
    CatalogoBuenaPractica,
    CatalogoEstandar,
    DiaHito,
    PmeAccion,
    PmeEstandarSeleccionado,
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
    assert r.text.count('name="estandares" value=') == 58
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
    assert "Hitos DIA vinculados" in r.text
    assert "Provisorio" not in r.text
    # Los formularios conservan borrador al guardar el otro (meta <-> acciones).
    assert 'data-draft-key="meta-' in r.text
    assert 'data-draft-key="accion-nueva-' in r.text
    assert "/static/js/form-drafts.js" in r.text
    assert 'data-thousands' in r.text
    assert "/static/js/thousands-format.js" in r.text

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
            "monto_estimado": "150.000",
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

    # Crear acción válida.
    r = _post_accion()
    assert r.status_code in (302, 303)
    accion = db_session.query(PmeAccion).first()
    assert accion is not None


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


def test_sync_estandares_desde_hitos_al_cargar_seleccion(client, db_session):
    _login(client)
    estandar = db_session.query(CatalogoEstandar).filter_by(codigo="1.1").first()
    assert estandar is not None
    seleccion = PmeEstandarSeleccionado(
        establecimiento_id=1, anio_escolar_id=1, anio_ciclo_pme=1, estandar_id=estandar.id
    )
    db_session.add(seleccion)
    db_session.flush()
    hito = DiaHito(establecimiento_id=1, anio_escolar_id=1, numero_hito=1, nombre="Diagnóstico")
    db_session.add(hito)
    db_session.flush()
    seleccion.hitos_dia.append(hito)
    # Evaluación DIA referenciando un estándar de otra subdimensión para cubrir esa rama.
    otro = db_session.query(CatalogoEstandar).filter_by(codigo="2.1").first()
    assert otro is not None
    otra_seleccion = PmeEstandarSeleccionado(
        establecimiento_id=1, anio_escolar_id=1, anio_ciclo_pme=1, estandar_id=otro.id
    )
    db_session.add(otra_seleccion)
    db_session.flush()
    curso = Curso(establecimiento_id=1, anio_escolar_id=1, codigo_curso="4A", nivel="4° Básico", letra="A")
    db_session.add(curso)
    db_session.flush()
    evaluacion = DiaEvaluacion(
        hito_id=hito.id,
        curso_id=curso.id,
        area="ACADEMICA",
        asignatura_o_dimension="Leng",
        estandar_id=otro.id,
    )
    db_session.add(evaluacion)
    db_session.commit()
    
    r = client.get("/evaluar/seleccion")
    assert r.status_code == 200
    db_session.expire_all()
    seleccionados = db_session.query(PmeEstandarSeleccionado).all()
    codigos = {s.estandar.codigo for s in seleccionados}
    # Subdimensión de 1.1 expandida (6 estándares) y la de 2.1.
    assert {"1.1", "1.2", "1.3", "1.4", "1.5", "1.6"}.issubset(codigos)
    assert "2.1" in codigos
    # Los checkboxes de los auto-agregados aparecen marcados.
    assert r.text.count('name="estandares" value=') == 58


def test_no_se_puede_desmarcar_estandar_con_hito_dia(client, db_session):
    _login(client)
    estandar = db_session.query(CatalogoEstandar).filter_by(codigo="1.1").first()
    assert estandar is not None
    seleccion = PmeEstandarSeleccionado(
        establecimiento_id=1, anio_escolar_id=1, anio_ciclo_pme=1, estandar_id=estandar.id
    )
    db_session.add(seleccion)
    db_session.flush()
    hito = DiaHito(establecimiento_id=1, anio_escolar_id=1, numero_hito=1, nombre="Diagnóstico")
    db_session.add(hito)
    db_session.flush()
    seleccion.hitos_dia.append(hito)
    db_session.commit()

    csrf = _csrf(client, "/evaluar/seleccion")
    r = client.post(
        "/evaluar/seleccion",
        data={"csrf_token": csrf, "anio_ciclo_pme": "1"},
        follow_redirects=False,
    )
    assert r.status_code == 400
    assert "hitos DIA" in r.text


def test_accion_talleres_requiere_si_no(client, db_session):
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
    r = client.post(
        "/evaluar/acciones",
        data={
            "csrf_token": csrf,
            "estandar_seleccionado_id": str(se.id),
            "nombre": "Acción solo funcionarios",
            "tiene_talleres_salidas": "0",
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    db_session.expire_all()
    accion = db_session.query(PmeAccion).first()
    assert accion is not None and accion.tiene_talleres_salidas is False

    r = client.get("/evaluar/despliegue")
    assert "¿Requiere talleres o salidas pedagógicas?" in r.text
    assert "No aplica: esta acción no requiere talleres" in r.text
    assert "Ir a Talleres e Instrumentos" not in r.text

    # Boton Si.
    csrf = _csrf(client, "/evaluar/despliegue")
    r = client.post(
        f"/evaluar/acciones/{accion.id}/talleres-requiere",
        data={"csrf_token": csrf, "tiene_talleres_salidas": "1"},
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    db_session.expire_all()
    assert db_session.get(PmeAccion, accion.id).tiene_talleres_salidas is True

    # Boton No otra vez.
    csrf = _csrf(client, "/evaluar/despliegue")
    r = client.post(
        f"/evaluar/acciones/{accion.id}/talleres-requiere",
        data={"csrf_token": csrf, "tiene_talleres_salidas": "0"},
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)
    db_session.expire_all()
    assert db_session.get(PmeAccion, accion.id).tiene_talleres_salidas is False

    # Valor invalido -> 400; accion inexistente -> 404.
    csrf = _csrf(client, "/evaluar/despliegue")
    r = client.post(
        f"/evaluar/acciones/{accion.id}/talleres-requiere",
        data={"csrf_token": csrf, "tiene_talleres_salidas": "quiza"},
        follow_redirects=False,
    )
    assert r.status_code == 400
    r = client.post(
        "/evaluar/acciones/9999/talleres-requiere",
        data={"csrf_token": csrf, "tiene_talleres_salidas": "1"},
        follow_redirects=False,
    )
    assert r.status_code == 404
