import csv
import io

import pytest
from openpyxl import Workbook

from app.models.dia import DiaEvaluacion, DiaResultadoEstudiante, EscalaTramoLogro
from app.models.nomina import Curso, Estudiante, Matricula
from app.models.pme import DiaHito
from app.services.appoderado_import import calcular_dv
from app.services.dia_import import (
    ErrorArchivoDia,
    clasificar_nota,
    generar_plantilla_csv,
    importar_resultados_dia,
    leer_archivo_dia,
    tramo_para_resultado,
)


def _run(cuerpo: str) -> str:
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _setup(db_session):
    hito = DiaHito(establecimiento_id=1, anio_escolar_id=1, numero_hito=1, nombre="Diagnóstico")
    curso = Curso(
        establecimiento_id=1,
        anio_escolar_id=1,
        codigo_curso="4A",
        nivel="4° Básico",
        letra="A",
    )
    db_session.add_all([hito, curso])
    db_session.flush()
    estudiantes = []
    for i, cuerpo in enumerate(("12345678", "11111111")):
        estudiante = Estudiante(
            run=_run(cuerpo),
            nombres=f"Estudiante {i + 1}",
            apellidos=f"Apellido {i + 1}",
            estado_matricula="REGULAR",
        )
        db_session.add(estudiante)
        db_session.flush()
        db_session.add(Matricula(estudiante_id=estudiante.id, curso_id=curso.id, anio_escolar_id=1, numero_lista=i + 1))
        estudiantes.append(estudiante)
    tramos = [
        EscalaTramoLogro(
            establecimiento_id=1, anio_escolar_id=1, nombre="Insuficiente", nota_min=1.0, nota_max=3.9, orden=1
        ),
        EscalaTramoLogro(
            establecimiento_id=1, anio_escolar_id=1, nombre="Logrado", nota_min=4.0, nota_max=4.7, orden=2
        ),
        EscalaTramoLogro(
            establecimiento_id=1, anio_escolar_id=1, nombre="Suficiente", nota_min=4.8, nota_max=5.4, orden=3
        ),
        EscalaTramoLogro(
            establecimiento_id=1, anio_escolar_id=1, nombre="Cumplidor", nota_min=5.5, nota_max=7.0, orden=4
        ),
    ]
    db_session.add_all(tramos)
    db_session.flush()
    evaluacion = DiaEvaluacion(
        hito_id=hito.id,
        curso_id=curso.id,
        area="ACADEMICA",
        asignatura_o_dimension="Lenguaje",
    )
    db_session.add(evaluacion)
    db_session.commit()
    return evaluacion, tramos, estudiantes


def _csv_bytes(encabezados: list[str], filas: list[list[object]], encoding: str = "utf-8-sig") -> bytes:
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(encabezados)
    for fila in filas:
        escritor.writerow(fila)
    return salida.getvalue().encode(encoding)


def test_leer_archivo_dia_csv_xlsx_y_errores_estructurales():
    contenido = _csv_bytes(
        ["run", "nota", "porcentaje", "habilidades"],
        [[_run("12345678"), "5.5", "70", '{"a": 1}']],
    )
    filas = leer_archivo_dia(contenido, "resultados.csv")
    assert filas[0]["run_estudiante"] == _run("12345678")
    assert filas[0]["puntaje_o_nota"] == "5.5"
    assert filas[0]["porcentaje_logro"] == "70"
    assert filas[0]["habilidades_detalle_json"] == '{"a": 1}'

    # CSV con punto y coma y codificación latin-1.
    texto = f'run_estudiante;puntaje_o_nota;habilidades_detalle_json\n{_run("12345678")};4,0;{{"nota": "óptimo"}}\n'
    filas = leer_archivo_dia(texto.encode("latin-1"), "resultados.csv")
    assert filas[0]["puntaje_o_nota"] == "4,0"
    assert "óptimo" in filas[0]["habilidades_detalle_json"]

    libro = Workbook()
    hoja = libro.active
    hoja.append(["run_estudiante", "puntaje_o_nota"])  # type: ignore[arg-type]
    hoja.append([_run("12345678"), 6.0])  # type: ignore[arg-type]
    buffer = io.BytesIO()
    libro.save(buffer)
    filas = leer_archivo_dia(buffer.getvalue(), "resultados.xlsx")
    assert filas[0]["run_estudiante"] == _run("12345678")
    assert filas[0]["puntaje_o_nota"] == 6.0

    with pytest.raises(ErrorArchivoDia, match="vacío"):
        leer_archivo_dia(b"", "x.csv")
    with pytest.raises(ErrorArchivoDia, match="Formato no soportado"):
        leer_archivo_dia(b"a,b", "x.pdf")
    with pytest.raises(ErrorArchivoDia, match="vacío"):
        leer_archivo_dia(b"\n\n", "x.csv")
    with pytest.raises(ErrorArchivoDia, match="Falta la columna obligatoria"):
        leer_archivo_dia(b"nota\n5.0\n", "x.csv")
    with pytest.raises(ErrorArchivoDia, match="XLSX"):
        leer_archivo_dia(b"no es excel", "x.xlsx")
    # XLSX sin filas.
    libro_vacio = Workbook()
    buffer_vacio = io.BytesIO()
    libro_vacio.save(buffer_vacio)
    with pytest.raises(ErrorArchivoDia, match="vacío"):
        leer_archivo_dia(buffer_vacio.getvalue(), "vacio.xlsx")


def test_clasificar_tramos_y_plantilla():
    tramos = [
        EscalaTramoLogro(establecimiento_id=1, anio_escolar_id=1, nombre="Insuficiente", nota_min=1.0, nota_max=3.9),
        EscalaTramoLogro(establecimiento_id=1, anio_escolar_id=1, nombre="Logrado", nota_min=4.0, nota_max=4.7),
        EscalaTramoLogro(establecimiento_id=1, anio_escolar_id=1, nombre="Suficiente", nota_min=4.8, nota_max=5.4),
        EscalaTramoLogro(establecimiento_id=1, anio_escolar_id=1, nombre="Cumplidor", nota_min=5.5, nota_max=7.0),
    ]
    assert clasificar_nota(4.0, tramos) == "Logrado"
    assert clasificar_nota(7.5, tramos) is None
    assert clasificar_nota(None, tramos) is None
    assert tramo_para_resultado(6.0, None, tramos) == "Cumplidor"
    assert tramo_para_resultado(None, 65.0, tramos) == "Suficiente"
    assert tramo_para_resultado(0.0, 60.0, tramos) == "Logrado"
    assert tramo_para_resultado(90.0, None, tramos) is None
    assert tramo_para_resultado(None, None, tramos) is None
    plantilla = generar_plantilla_csv()
    assert "run_estudiante" in plantilla
    assert _run("12345678") in plantilla


def test_importar_resultados_dia_validaciones_y_upsert(db_session):
    evaluacion, tramos, estudiantes = _setup(db_session)

    # Archivo estructural inválido.
    res = importar_resultados_dia(
        db_session, archivo_nombre="x.pdf", contenido=b"a", evaluacion=evaluacion, tramos=tramos
    )
    assert res.errores == 1 and res.filas == 0

    # Múltiples errores de validación.
    contenido_malo = _csv_bytes(
        ["run_estudiante", "puntaje_o_nota", "porcentaje_logro", "habilidades_detalle_json"],
        [
            ["no-es-run", "5.0", "", ""],
            [_run("99999999"), "5.0", "", ""],
            [_run("12345678"), "abc", "xyz", "no-json"],
            [_run("12345678"), "-1", "101", ""],
            [_run("12345678"), "", "", ""],
        ],
    )
    res = importar_resultados_dia(
        db_session, archivo_nombre="malo.csv", contenido=contenido_malo, evaluacion=evaluacion, tramos=tramos
    )
    assert res.errores > 0
    assert res.nuevos == 0 and res.actualizados == 0
    assert any("no está matriculado" in e for e in res.detalle_errores)
    assert any("duplicado" in e for e in res.detalle_errores)
    assert any("debe ser numérico" in e for e in res.detalle_errores)
    assert any("entre 0 y 100" in e for e in res.detalle_errores)
    assert any("debe indicar puntaje_o_nota o porcentaje_logro" in e for e in res.detalle_errores)
    assert any("JSON válido" in e for e in res.detalle_errores)
    assert db_session.query(DiaResultadoEstudiante).count() == 0

    contenido = _csv_bytes(
        ["run_estudiante", "puntaje_o_nota", "porcentaje_logro", "habilidades_detalle_json"],
        [
            [_run("12345678"), "6.0", "", '{"a": "logrado"}'],
            [_run("11111111"), "", "65", ""],
        ],
    )
    res = importar_resultados_dia(
        db_session, archivo_nombre="ok.csv", contenido=contenido, evaluacion=evaluacion, tramos=tramos
    )
    assert res.errores == 0 and res.filas == 2 and res.nuevos == 2 and res.actualizados == 0
    resultados = db_session.query(DiaResultadoEstudiante).all()
    assert len(resultados) == 2
    assert {r.tramo_clasificacion for r in resultados} == {"Cumplidor", "Suficiente"}

    # Segunda importación: actualiza sin duplicar.
    contenido2 = _csv_bytes(
        ["run_estudiante", "puntaje_o_nota", "porcentaje_logro", "habilidades_detalle_json"],
        [
            [_run("12345678"), "4.5", "", ""],
            [_run("11111111"), "6.8", "", ""],
        ],
    )
    res2 = importar_resultados_dia(
        db_session, archivo_nombre="ok2.csv", contenido=contenido2, evaluacion=evaluacion, tramos=tramos
    )
    assert res2.errores == 0 and res2.nuevos == 0 and res2.actualizados == 2
    db_session.expire_all()
    resultados = db_session.query(DiaResultadoEstudiante).all()
    assert len(resultados) == 2
    assert {r.tramo_clasificacion for r in resultados} == {"Logrado", "Cumplidor"}
    assert estudiantes[0].id in {r.estudiante_id for r in resultados}
