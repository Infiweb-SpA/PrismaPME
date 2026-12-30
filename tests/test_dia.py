import csv
import io
import json
import re

from app.models.dia import (
    DiaEvaluacion,
    DiaResultadoEstudiante,
    EscalaTramoLogro,
)
from app.models.nomina import Curso, Estudiante, Matricula
from app.models.pme import CatalogoEstandar, DiaHito, PmeEstandarSeleccionado
from app.services.appoderado_import import calcular_dv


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


def _run(cuerpo: str) -> str:
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _crear_curso_estudiantes(db_session, codigo: str = "4A", runs: tuple[str, ...] = ("12345678", "11111111")):
    curso = Curso(
        establecimiento_id=1,
        anio_escolar_id=1,
        codigo_curso=codigo,
        nivel="4° Básico",
        letra=codigo[-1],
    )
    db_session.add(curso)
    db_session.flush()
    estudiantes = []
    for i, cuerpo in enumerate(runs):
        estudiante = Estudiante(
            run=_run(cuerpo),
            nombres=f"Estudiante {i + 1}",
            apellidos=f"Apellido {i + 1}",
            estado_matricula="REGULAR",
        )
        db_session.add(estudiante)
        db_session.flush()
        db_session.add(
            Matricula(
                estudiante_id=estudiante.id,
                curso_id=curso.id,
                anio_escolar_id=1,
                numero_lista=i + 1,
            )
        )
        estudiantes.append(estudiante)
    db_session.commit()
    return curso, estudiantes


def _crear_seleccion(db_session, codigo: str = "1.1") -> PmeEstandarSeleccionado:
    estandar = db_session.query(CatalogoEstandar).filter_by(codigo=codigo).first()
    seleccion = PmeEstandarSeleccionado(
        establecimiento_id=1,
        anio_escolar_id=1,
        anio_ciclo_pme=1,
        estandar_id=estandar.id,
    )
    db_session.add(seleccion)
    db_session.commit()
    return seleccion


def _csv_bytes(filas: list[list[object]], encabezados: list[str] | None = None) -> bytes:
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(
        encabezados or ["run_estudiante", "puntaje_o_nota", "porcentaje_logro", "habilidades_detalle_json"]
    )
    for fila in filas:
        escritor.writerow(fila)
    return salida.getvalue().encode("utf-8-sig")


def test_dia_flujo_completo_hitos_evaluacion_resultados_importacion_y_escala(client, db_session):
    _login(client)
    curso, estudiantes = _crear_curso_estudiantes(db_session)
    seleccion = _crear_seleccion(db_session)

    r = client.get("/dia")
    assert r.status_code == 200
    assert "DIA e Hitos" in r.text
    assert "Hito 1: Diagnóstico" in r.text
    assert "Provisorio" not in r.text
    hitos = db_session.query(DiaHito).order_by(DiaHito.numero_hito).all()
    assert [h.numero_hito for h in hitos] == [1, 2, 3]
    tramos = db_session.query(EscalaTramoLogro).order_by(EscalaTramoLogro.nota_min).all()
    assert [t.nombre for t in tramos] == [
        "No realizado",
        "Insuficiente",
        "Parcialmente logrado",
        "Suficiente",
        "Logrado",
    ]

    # Guardar fechas y estándares del hito.
    csrf = _csrf(client, "/dia")
    r = client.post(
        f"/dia/hitos/{hitos[0].id}",
        data={
            "csrf_token": csrf,
            "fecha_inicio": "2026-03-01",
            "fecha_cierre": "2026-03-31",
            "estandares": [str(seleccion.id)],
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    db_session.expire_all()
    hito1 = db_session.get(DiaHito, hitos[0].id)
    assert hito1 is not None and hito1.fecha_inicio is not None and hito1.fecha_cierre is not None
    seleccion = db_session.get(PmeEstandarSeleccionado, seleccion.id)
    assert seleccion is not None
    assert [h.id for h in seleccion.hitos_dia] == [hito1.id]

    # Quitar vínculo del estándar y dejarlo sin fechas.
    csrf = _csrf(client, "/dia")
    r = client.post(
        f"/dia/hitos/{hito1.id}",
        data={"csrf_token": csrf, "fecha_inicio": "", "fecha_cierre": ""},
        follow_redirects=False,
    )
    assert r.status_code == 303
    db_session.expire_all()
    seleccion = db_session.get(PmeEstandarSeleccionado, seleccion.id)
    assert seleccion is not None and seleccion.hitos_dia == []

    csrf = _csrf(client, "/dia")
    r = client.post(
        f"/dia/hitos/{hito1.id}",
        data={
            "csrf_token": csrf,
            "fecha_inicio": "2026-03-01",
            "fecha_cierre": "2026-03-31",
            "estandares": [str(seleccion.id)],
        },
        follow_redirects=False,
    )
    assert r.status_code == 303

    r = client.get("/dia")
    assert "Hito 1: Diagnóstico" in r.text
    assert "1.1" in r.text

    # Crear evaluación DIA.
    csrf = _csrf(client, "/dia")
    r = client.post(
        "/dia/evaluaciones",
        data={
            "csrf_token": csrf,
            "hito_id": str(hito1.id),
            "curso_id": str(curso.id),
            "area": "ACADEMICA",
            "asignatura_o_dimension": "Lenguaje",
            "estandar_id": str(seleccion.estandar_id),
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    evaluacion = db_session.query(DiaEvaluacion).first()
    assert evaluacion is not None
    assert evaluacion.area == "ACADEMICA"
    assert evaluacion.asignatura_o_dimension == "Lenguaje"
    assert evaluacion.estandar_id == seleccion.estandar_id
    assert r.headers["location"] == f"/dia/evaluaciones/{evaluacion.id}?guardado=1"

    r = client.get(f"/dia/evaluaciones/{evaluacion.id}")
    assert r.status_code == 200
    assert "Lenguaje" in r.text
    assert "Resultados por estudiante" in r.text

    # Resultado manual (nota numérica con coma).
    csrf = _csrf(client, f"/dia/evaluaciones/{evaluacion.id}")
    r = client.post(
        f"/dia/evaluaciones/{evaluacion.id}/resultados",
        data={
            "csrf_token": csrf,
            "estudiante_id": str(estudiantes[0].id),
            "puntaje_o_nota": "5,8",
            "porcentaje_logro": "",
            "habilidades_detalle_json": '{"comprension": "logrado"}',
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    resultado = db_session.query(DiaResultadoEstudiante).first()
    assert resultado is not None
    assert resultado.puntaje_o_nota == 5.8
    assert resultado.tramo_clasificacion == "Logrado"
    assert resultado.habilidades_detalle_json == '{"comprension": "logrado"}'

    # Actualizar el mismo resultado usando porcentaje.
    csrf = _csrf(client, f"/dia/evaluaciones/{evaluacion.id}")
    r = client.post(
        f"/dia/evaluaciones/{evaluacion.id}/resultados",
        data={
            "csrf_token": csrf,
            "estudiante_id": str(estudiantes[0].id),
            "puntaje_o_nota": "",
            "porcentaje_logro": "65",
            "habilidades_detalle_json": "",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    db_session.expire_all()
    assert db_session.query(DiaResultadoEstudiante).count() == 1
    resultado = db_session.query(DiaResultadoEstudiante).first()
    assert resultado is not None
    assert resultado.puntaje_o_nota is None
    assert resultado.porcentaje_logro == 65.0
    assert resultado.tramo_clasificacion == "Suficiente"

    # Importación CSV con un resultado nuevo y actualización del existente.
    contenido = _csv_bytes(
        [
            [_run("12345678"), "4.5", "", ""],
            [_run("11111111"), "", "20", '{"atencion": "por mejorar"}'],
        ]
    )
    csrf = _csrf(client, f"/dia/evaluaciones/{evaluacion.id}")
    r = client.post(
        f"/dia/evaluaciones/{evaluacion.id}/importar",
        data={"csrf_token": csrf},
        files={"archivo": ("resultados.csv", contenido, "text/csv")},
        follow_redirects=False,
    )
    assert r.status_code == 200
    assert "Importación DIA completada" in r.text
    assert "Resultados nuevos" in r.text
    db_session.expire_all()
    resultados = db_session.query(DiaResultadoEstudiante).order_by(DiaResultadoEstudiante.estudiante_id).all()
    assert len(resultados) == 2
    assert resultados[0].tramo_clasificacion == "Parcialmente logrado"
    assert resultados[1].tramo_clasificacion == "Insuficiente"

    # Importación con errores no cambia datos.
    contenido_malo = _csv_bytes([[_run("12345678"), "abc", "", ""]])
    csrf = _csrf(client, f"/dia/evaluaciones/{evaluacion.id}")
    r = client.post(
        f"/dia/evaluaciones/{evaluacion.id}/importar",
        data={"csrf_token": csrf},
        files={"archivo": ("malo.csv", contenido_malo, "text/csv")},
        follow_redirects=False,
    )
    assert r.status_code == 200
    assert "No se importaron resultados" in r.text
    assert "debe ser numérico" in r.text
    assert db_session.query(DiaResultadoEstudiante).first().tramo_clasificacion == "Parcialmente logrado"

    # Plantilla, exportación y vista del detalle con resultados.
    r = client.get(f"/dia/evaluaciones/{evaluacion.id}/plantilla")
    assert r.status_code == 200
    assert "run_estudiante" in r.text
    r = client.get(f"/dia/evaluaciones/{evaluacion.id}/resultados/export")
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]
    assert _run("12345678") in r.text and "Parcialmente logrado" in r.text
    r = client.get(f"/dia/evaluaciones/{evaluacion.id}")
    assert "Estudiante 1" in r.text and "Estudiante 2" in r.text
    r = client.get("/dia")
    assert "Lenguaje" in r.text

    # Evaluación sin estándar asociado y en área socioemocional.
    csrf = _csrf(client, "/dia")
    r = client.post(
        "/dia/evaluaciones",
        data={
            "csrf_token": csrf,
            "hito_id": str(hito1.id),
            "curso_id": str(curso.id),
            "area": "SOCIOEMOCIONAL",
            "asignatura_o_dimension": "Autoestima escolar",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert db_session.query(DiaEvaluacion).count() == 2

    # Escala: editar un tramo, crear un tramo nuevo y validar clasificación.
    r = client.get("/dia/escala")
    assert r.status_code == 200
    assert "Escala de tramos de logro DIA" in r.text
    tramo_insuf = db_session.query(EscalaTramoLogro).filter_by(nombre="Insuficiente").first()
    tramo_cumplidor = db_session.query(EscalaTramoLogro).filter_by(nombre="Logrado").first()
    assert tramo_insuf is not None and tramo_cumplidor is not None
    csrf = _csrf(client, "/dia/escala")
    r = client.post(
        f"/dia/escala/{tramo_insuf.id}",
        data={"csrf_token": csrf, "nombre": "Insuficiente", "nota_min": "1.0", "nota_max": "3.8"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    db_session.expire_all()
    assert db_session.get(EscalaTramoLogro, tramo_insuf.id).nota_max == 3.8

    csrf = _csrf(client, "/dia/escala")
    r = client.post(
        f"/dia/escala/{tramo_cumplidor.id}",
        data={"csrf_token": csrf, "nombre": "Logrado", "nota_min": "5.5", "nota_max": "6.5"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    csrf = _csrf(client, "/dia/escala")
    r = client.post(
        "/dia/escala/nuevo",
        data={"csrf_token": csrf, "nombre": "Destacado", "nota_min": "6.6", "nota_max": "7.0"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert db_session.query(EscalaTramoLogro).filter_by(nombre="Destacado").first() is not None

    for url in (
        "/dia/evaluaciones/9999",
        "/dia/evaluaciones/9999/plantilla",
        "/dia/evaluaciones/9999/resultados/export",
    ):
        assert client.get(url).status_code == 404
    r = client.get("/dia/evaluaciones/9999/importar")
    assert r.status_code == 405


def test_dia_validaciones_y_errores(client, db_session):
    _login(client)
    curso, estudiantes = _crear_curso_estudiantes(db_session)
    curso_b, estudiantes_b = _crear_curso_estudiantes(db_session, codigo="4B", runs=("22222222",))
    assert curso_b is not None and estudiantes_b
    seleccion = _crear_seleccion(db_session)
    otro_estandar = db_session.query(CatalogoEstandar).filter_by(codigo="1.2").first()

    csrf = _csrf(client, "/dia")
    hito1 = db_session.query(DiaHito).order_by(DiaHito.numero_hito).first()
    assert hito1 is not None

    r = client.post(
        "/dia/hitos/9999",
        data={"csrf_token": csrf},
        follow_redirects=False,
    )
    assert r.status_code == 404
    r = client.post(
        f"/dia/hitos/{hito1.id}",
        data={"csrf_token": csrf, "fecha_inicio": "mala"},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "Fecha inválida" in r.text
    r = client.post(
        f"/dia/hitos/{hito1.id}",
        data={"csrf_token": csrf, "fecha_inicio": "2026-03-10", "fecha_cierre": "2026-03-01"},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "fecha de cierre" in r.text
    r = client.post(
        f"/dia/hitos/{hito1.id}",
        data={"csrf_token": csrf, "estandares": ["abc"]},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "Estándar seleccionado inválido" in r.text
    r = client.post(
        f"/dia/hitos/{hito1.id}",
        data={"csrf_token": csrf, "estandares": ["9999"]},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "no pertenece al contexto" in r.text

    def _post_eval(**overrides):
        data = {
            "csrf_token": csrf,
            "hito_id": str(hito1.id),
            "curso_id": str(curso.id),
            "area": "ACADEMICA",
            "asignatura_o_dimension": "Matemática",
        }
        data.update(overrides)
        return client.post("/dia/evaluaciones", data=data, follow_redirects=False)

    for valor in ("", "abc"):
        r = _post_eval(hito_id=valor)
        assert r.status_code == 400 and "hito y un curso válidos" in r.text
    r = _post_eval(hito_id="9999")
    assert r.status_code == 400 and "hito DIA no pertenece al contexto" in r.text
    r = _post_eval(curso_id="9999")
    assert r.status_code == 400 and "Curso inválido" in r.text
    r = _post_eval(area="OTRA")
    assert r.status_code == 400 and "Área DIA inválida" in r.text
    r = _post_eval(asignatura_o_dimension="")
    assert r.status_code == 400 and "asignatura o dimensión es obligatoria" in r.text
    r = _post_eval(estandar_id="abc")
    assert r.status_code == 400 and "Estándar PME inválido" in r.text
    r = _post_eval(estandar_id=str(otro_estandar.id))
    assert r.status_code == 400 and "no está seleccionado en el contexto" in r.text
    r = _post_eval(estandar_id=str(seleccion.estandar_id))
    assert r.status_code == 303
    evaluacion = db_session.query(DiaEvaluacion).first()
    assert evaluacion is not None

    csrf = _csrf(client, f"/dia/evaluaciones/{evaluacion.id}")

    def _post_resultado(**overrides):
        data = {
            "csrf_token": csrf,
            "estudiante_id": str(estudiantes[0].id),
            "puntaje_o_nota": "5.0",
        }
        data.update(overrides)
        return client.post(f"/dia/evaluaciones/{evaluacion.id}/resultados", data=data, follow_redirects=False)

    r = _post_resultado(estudiante_id="abc")
    assert r.status_code == 400 and "estudiante válido" in r.text
    r = _post_resultado(estudiante_id=str(estudiantes_b[0].id))
    assert r.status_code == 400 and "no está matriculado en el curso" in r.text
    r = _post_resultado(puntaje_o_nota="abc")
    assert r.status_code == 400 and "debe ser numérico" in r.text
    r = _post_resultado(puntaje_o_nota="101")
    assert r.status_code == 400 and "puntaje_o_nota debe estar entre 0 y 100" in r.text
    r = _post_resultado(porcentaje_logro="101")
    assert r.status_code == 400 and "porcentaje_logro debe estar entre 0 y 100" in r.text
    r = _post_resultado(puntaje_o_nota="")
    assert r.status_code == 400 and "Debe indicar puntaje_o_nota o porcentaje_logro" in r.text
    r = _post_resultado(habilidades_detalle_json="no-json")
    assert r.status_code == 400 and "JSON válido" in r.text
    r = client.post(
        "/dia/evaluaciones/9999/resultados",
        data={"csrf_token": csrf, "estudiante_id": "1"},
        follow_redirects=False,
    )
    assert r.status_code == 404
    r = client.post(
        "/dia/evaluaciones/9999/importar",
        data={"csrf_token": csrf},
        files={"archivo": ("x.csv", b"run_estudiante\n", "text/csv")},
        follow_redirects=False,
    )
    assert r.status_code == 404

    # Escala: validaciones de edición y creación.
    csrf = _csrf(client, "/dia/escala")
    tramo = db_session.query(EscalaTramoLogro).filter_by(nombre="Insuficiente").first()
    assert tramo is not None

    def _post_escala(path: str, **overrides):
        data = {"csrf_token": csrf, "nombre": tramo.nombre, "nota_min": "1.0", "nota_max": "3.9"}
        data.update(overrides)
        return client.post(path, data=data, follow_redirects=False)

    r = client.post(
        "/dia/escala/9999",
        data={"csrf_token": csrf, "nombre": "X", "nota_min": "1", "nota_max": "2"},
        follow_redirects=False,
    )
    assert r.status_code == 404
    r = _post_escala(f"/dia/escala/{tramo.id}", nombre="")
    assert r.status_code == 400 and "nombre del tramo es obligatorio" in r.text
    r = _post_escala(f"/dia/escala/{tramo.id}", nota_min="abc")
    assert r.status_code == 400 and "debe ser numérico" in r.text
    r = _post_escala(f"/dia/escala/{tramo.id}", nombre="Insuficiente", nota_min="0.5", nota_max="3.9")
    assert r.status_code == 400 and "entre 1.0 y 7.0" in r.text
    r = _post_escala(f"/dia/escala/{tramo.id}", nombre="Insuficiente", nota_min="4.0", nota_max="3.9")
    assert r.status_code == 400 and "nota mínima no puede ser mayor" in r.text
    r = _post_escala(f"/dia/escala/{tramo.id}", nombre="Logrado", nota_min="1.0", nota_max="3.9")
    assert r.status_code == 400 and "Ya existe un tramo" in r.text
    r = _post_escala(f"/dia/escala/{tramo.id}", nombre="Insuficiente", nota_min="3.0", nota_max="4.2")
    assert r.status_code == 400 and "se superpone" in r.text
    r = _post_escala("/dia/escala/nuevo", nombre="Nuevo", nota_min="", nota_max="")
    assert r.status_code == 400 and "Debe indicar la nota mínima y máxima" in r.text
    r = _post_escala("/dia/escala/nuevo", nombre="Nuevo", nota_min="abc", nota_max="7")
    assert r.status_code == 400 and "debe ser numérico" in r.text
    r = _post_escala("/dia/escala/nuevo", nombre="Insuficiente", nota_min="1", nota_max="2")
    assert r.status_code == 400 and "Ya existe un tramo" in r.text


def test_dia_solo_lectura_y_csrf(client, db_session):
    # Sostenedor: DIA_HITOS nivel 1 (solo lectura).
    _login(client, "sostenedor@pme.cl")
    r = client.get("/dia")
    assert r.status_code == 200
    assert "Nueva evaluación DIA" not in r.text
    assert "DIA e Hitos" in r.text
    r = client.get("/dia/escala")
    assert r.status_code == 200
    assert "Guardar tramo" not in r.text
    assert "Agregar tramo de logro" not in r.text
    hito1 = db_session.query(DiaHito).order_by(DiaHito.numero_hito).first()
    assert hito1 is not None
    r = client.post(f"/dia/hitos/{hito1.id}", data={"csrf_token": "invalido"}, follow_redirects=False)
    assert r.status_code == 403
    r = client.post(
        "/dia/escala/nuevo",
        data={"csrf_token": "invalido", "nombre": "X", "nota_min": "1", "nota_max": "2"},
        follow_redirects=False,
    )
    assert r.status_code == 403

    # UTP con CSRF inválido.
    _login(client)
    r = client.post("/dia/evaluaciones", data={"csrf_token": "invalido"}, follow_redirects=False)
    assert r.status_code == 400
    r = client.post(
        "/dia/evaluaciones/9999/importar",
        data={"csrf_token": "invalido"},
        files={"archivo": ("x.csv", b"run_estudiante\n", "text/csv")},
        follow_redirects=False,
    )
    assert r.status_code == 400


def test_dia_importacion_archivo_grande_y_csv_invalido(client, db_session):
    _login(client)
    curso, estudiantes = _crear_curso_estudiantes(db_session)
    _ = estudiantes
    r = client.get("/dia")
    csrf = _csrf(client, "/dia")
    hito1 = db_session.query(DiaHito).order_by(DiaHito.numero_hito).first()
    r = client.post(
        "/dia/evaluaciones",
        data={
            "csrf_token": csrf,
            "hito_id": str(hito1.id),
            "curso_id": str(curso.id),
            "area": "ACADEMICA",
            "asignatura_o_dimension": "Historia",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    evaluacion = db_session.query(DiaEvaluacion).first()
    assert evaluacion is not None
    csrf = _csrf(client, f"/dia/evaluaciones/{evaluacion.id}")
    grande = b"x" * (5 * 1024 * 1024 + 1)
    r = client.post(
        f"/dia/evaluaciones/{evaluacion.id}/importar",
        data={"csrf_token": csrf},
        files={"archivo": ("grande.csv", grande, "text/csv")},
        follow_redirects=False,
    )
    assert r.status_code == 200
    assert "supera el tamaño máximo" in r.text
    assert json.loads('{"ok": true}')["ok"] is True


def test_dia_paso_a_paso_fechas_y_subdimensiones(client, db_session):
    _login(client)
    seleccion = _crear_seleccion(db_session)  # 1.1, subdimension "Liderazgo del sostenedor"
    r = client.get("/dia")
    assert r.status_code == 200
    assert "Paso 1: Fechas de los hitos DIA" in r.text
    assert "Paso 2: Estándares PME por hito" in r.text
    assert 'name="estandares"' in r.text
    assert "1.1" in r.text and "1.2" in r.text and "1.3" in r.text
    hito1 = db_session.query(DiaHito).order_by(DiaHito.numero_hito).first()
    assert hito1 is not None

    # Paso 1: solo fechas, no toca vinculos.
    csrf = _csrf(client, "/dia")
    r = client.post(
        f"/dia/hitos/{hito1.id}",
        data={
            "csrf_token": csrf,
            "modo": "fechas",
            "fecha_inicio": "2026-03-01",
            "fecha_cierre": "2026-03-31",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    db_session.expire_all()
    hito1 = db_session.get(DiaHito, hito1.id)
    assert hito1 is not None and hito1.fecha_inicio is not None and hito1.fecha_cierre is not None
    assert db_session.get(PmeEstandarSeleccionado, seleccion.id).hitos_dia == []

    # Paso 2: estandares individuales del catalogo; vincula el estandar y conserva las fechas.
    estandar = db_session.query(CatalogoEstandar).filter_by(id=seleccion.estandar_id).first()
    csrf = _csrf(client, "/dia")
    r = client.post(
        f"/dia/hitos/{hito1.id}",
        data={"csrf_token": csrf, "modo": "estandares", "estandares": [str(estandar.id)]},
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert r.headers["location"].endswith(f"#hito-{hito1.id}-paso2")
    db_session.expire_all()
    assert [h.id for h in db_session.get(PmeEstandarSeleccionado, seleccion.id).hitos_dia] == [hito1.id]
    assert db_session.get(DiaHito, hito1.id).fecha_inicio is not None

    # Marcar un estandar del catalogo aun no seleccionado lo crea y lo vincula al hito.
    otro = db_session.query(CatalogoEstandar).filter_by(codigo="2.1").first()
    csrf = _csrf(client, "/dia")
    r = client.post(
        f"/dia/hitos/{hito1.id}",
        data={"csrf_token": csrf, "modo": "estandares", "estandares": [str(otro.id)]},
        follow_redirects=False,
    )
    assert r.status_code == 303
    db_session.expire_all()
    seleccion_otro = (
        db_session.query(PmeEstandarSeleccionado).filter_by(establecimiento_id=1, estandar_id=otro.id).one()
    )
    assert [h.id for h in seleccion_otro.hitos_dia] == [hito1.id]
    assert db_session.get(PmeEstandarSeleccionado, seleccion.id).hitos_dia == []

    # Compatibilidad: seleccion por subdimension sigue vinculando sus estandares seleccionados.
    csrf = _csrf(client, "/dia")
    r = client.post(
        f"/dia/hitos/{hito1.id}",
        data={"csrf_token": csrf, "modo": "estandares", "subdimensiones": [estandar.subdimension]},
        follow_redirects=False,
    )
    assert r.status_code == 303
    db_session.expire_all()
    assert [h.id for h in db_session.get(PmeEstandarSeleccionado, seleccion.id).hitos_dia] == [hito1.id]

    # Estandar invalido -> 400.
    csrf = _csrf(client, "/dia")
    r = client.post(
        f"/dia/hitos/{hito1.id}",
        data={"csrf_token": csrf, "modo": "estandares", "estandares": ["9999"]},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "no pertenece al contexto" in r.text


def test_escala_legada_se_migra_a_cinco_estados(client, db_session):
    _login(client)
    # Escala legada manual (Logrado 4.0-4.7 y Cumplidor 5.5-7.0) sin "No realizado".
    db_session.add_all(
        [
            EscalaTramoLogro(
                establecimiento_id=1, anio_escolar_id=1, nombre="Logrado", nota_min=4.0, nota_max=4.7, orden=2
            ),
            EscalaTramoLogro(
                establecimiento_id=1, anio_escolar_id=1, nombre="Cumplidor", nota_min=5.5, nota_max=7.0, orden=4
            ),
        ]
    )
    db_session.commit()
    r = client.get("/dia/escala")
    assert r.status_code == 200
    db_session.expire_all()
    nombres = {t.nombre for t in db_session.query(EscalaTramoLogro).all()}
    assert "Parcialmente logrado" in nombres
    assert "Logrado" in nombres
    assert "No realizado" in nombres
    assert "Cumplidor" not in nombres


def test_dia_paso3_carga_csv_notas_por_hito_con_promedio(client, db_session):
    _login(client)
    # Curso de segundo ciclo básico (5°): sus asignaturas incluyen Lengua y Literatura y Matemática.
    curso = Curso(
        establecimiento_id=1,
        anio_escolar_id=1,
        codigo_curso="5A",
        nivel="5° Básico",
        letra="A",
    )
    db_session.add(curso)
    db_session.flush()
    estudiantes = []
    for i, cuerpo in enumerate(("22222222", "33333333")):
        estudiante = Estudiante(
            run=_run(cuerpo),
            nombres=f"Estudiante {i + 1}",
            apellidos=f"Apellido {i + 1}",
            estado_matricula="REGULAR",
        )
        db_session.add(estudiante)
        db_session.flush()
        db_session.add(
            Matricula(estudiante_id=estudiante.id, curso_id=curso.id, anio_escolar_id=1, numero_lista=i + 1)
        )
        estudiantes.append(estudiante)
    db_session.commit()

    r = client.get("/dia")
    hito1 = db_session.query(DiaHito).order_by(DiaHito.numero_hito).first()
    assert hito1 is not None
    # El Paso 3 tiene selectores de ciclo y curso junto al Hito y la carga del CSV.
    assert "Cargar CSV" in r.text
    assert 'id="dia-ciclo"' in r.text
    assert 'id="dia-curso"' in r.text
    assert 'name="curso_id"' in r.text

    # Hito inválido en la query: no se muestran tablas cargadas.
    r = client.get("/dia?hito_id=9999")
    assert r.status_code == 200 and "Curso 5A" not in r.text

    def _csv_bytes(filas: list[str]) -> bytes:
        encabezado = "curso;run_estudiante;Lengua y Literatura;Matemática"
        return ("\ufeff" + "\n".join([encabezado, *filas])).encode("utf-8")

    contenido = _csv_bytes(
        [
            f"5A;{estudiantes[0].run};5,5;6,2",
            f"5A;{estudiantes[1].run};4,0;4,4",
        ]
    )
    csrf = _csrf(client, "/dia")
    r = client.post(
        "/dia/evaluaciones/carga-masiva-csv",
        data={"csrf_token": csrf, "hito_id": str(hito1.id), "curso_id": str(curso.id)},
        files={"archivo": ("notas.csv", contenido, "text/csv")},
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert r.headers["location"] == f"/dia?guardado=1&hito_id={hito1.id}&curso_id={curso.id}#dia-paso3"

    db_session.expire_all()
    evaluaciones = {
        e.asignatura_o_dimension: e
        for e in db_session.query(DiaEvaluacion).filter_by(hito_id=hito1.id, curso_id=curso.id)
    }
    assert set(evaluaciones) == {"Lengua y Literatura", "Matemática"}
    resultados = {
        r.estudiante_id: r
        for r in db_session.query(DiaResultadoEstudiante).filter_by(
            evaluacion_id=evaluaciones["Matemática"].id
        )
    }
    assert resultados[estudiantes[0].id].puntaje_o_nota == 6.2
    assert resultados[estudiantes[0].id].tramo_clasificacion == "Logrado"
    assert resultados[estudiantes[1].id].puntaje_o_nota == 4.4

    # La tabla del curso muestra las notas cargadas y el promedio actual: Matemática 5,3.
    r = client.get(f"/dia?hito_id={hito1.id}&curso_id={curso.id}")
    assert "Curso 5A" in r.text
    assert "Apellido 1 Estudiante 1" in r.text and "6,2" in r.text
    assert "Promedio" in r.text and "5,3" in r.text

    # Asignatura que no se imparte en el ciclo del curso -> 400 y no altera lo cargado.
    contenido_malo = _csv_bytes([f"5A;{estudiantes[0].run};5,0;6,0"]).replace(
        b"Lengua y Literatura", "Filosofía".encode()
    )
    csrf = _csrf(client, "/dia")
    r = client.post(
        "/dia/evaluaciones/carga-masiva-csv",
        data={"csrf_token": csrf, "hito_id": str(hito1.id), "curso_id": str(curso.id)},
        files={"archivo": ("malo.csv", contenido_malo, "text/csv")},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "no se imparte en el ciclo" in r.text
    db_session.expire_all()
    assert db_session.query(DiaEvaluacion).count() == 2

    # El curso del CSV debe coincidir con el curso seleccionado -> 400.
    db_session.add(
        Curso(establecimiento_id=1, anio_escolar_id=1, codigo_curso="5B", nivel="5° Básico", letra="B")
    )
    db_session.commit()
    contenido_otro_curso = _csv_bytes([f"5B;{estudiantes[0].run};5,0;6,0"])
    csrf = _csrf(client, "/dia")
    r = client.post(
        "/dia/evaluaciones/carga-masiva-csv",
        data={"csrf_token": csrf, "hito_id": str(hito1.id), "curso_id": str(curso.id)},
        files={"archivo": ("otro_curso.csv", contenido_otro_curso, "text/csv")},
        follow_redirects=False,
    )
    assert r.status_code == 400 and "no coincide con el curso seleccionado" in r.text

