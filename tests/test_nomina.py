import csv
import io
import re
from datetime import date

import pytest
from openpyxl import Workbook

from app.models.core_auth import AnioEscolar, EstadoAnio, Usuario
from app.models.nomina import (
    Apoderado,
    Curso,
    Estudiante,
    EstudianteApoderado,
    LogImportacionAppoderado,
    Matricula,
)
from app.services.appoderado_import import (
    COLUMNAS_PLANTILLA,
    ErrorArchivo,
    calcular_dv,
    generar_plantilla_csv,
    importar_appoderado,
    leer_archivo,
    normalizar_run,
)

REQUERIDAS = [
    "codigo_curso",
    "nivel",
    "letra",
    "run_estudiante",
    "nombres_estudiante",
    "apellidos_estudiante",
    "run_apoderado",
    "nombres_apoderado",
    "apellidos_apoderado",
]


def _run(cuerpo: str) -> str:
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _csv(encabezados: list[str], filas: list[list[object]]) -> bytes:
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(encabezados)
    for fila in filas:
        escritor.writerow(fila)
    return salida.getvalue().encode("utf-8-sig")


def _fila_basica(
    codigo: str = "4A",
    nivel: str = "4° Básico",
    letra: str = "A",
    run_est: str | None = None,
    run_apod: str | None = None,
) -> list[object]:
    return [
        codigo,
        nivel,
        letra,
        run_est or _run("12345678"),
        "Ana María",
        "Pérez Soto",
        run_apod or _run("11111111"),
        "Juan",
        "Pérez Rojas",
    ]


def _login(client, email: str, password: str = "admin123"):
    r = client.get("/login")
    csrf = re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)
    return client.post(
        "/login",
        data={
            "email": email,
            "password": password,
            "establecimiento_id": "1",
            "anio_escolar_id": "1",
            "csrf_token": csrf,
        },
        follow_redirects=False,
    )


def _csrf(client, path: str) -> str:
    r = client.get(path)
    return re.search(r'name="csrf_token" value="([^"]+)"', r.text).group(1)


def test_run_y_helpers():
    assert calcular_dv("11111111") == "1"
    assert calcular_dv("12345678") == "5"
    assert normalizar_run("11.111.111-1") == "11111111-1"
    assert normalizar_run("12345678-5") == "12345678-5"
    with pytest.raises(ValueError):
        normalizar_run("12345678-0")
    with pytest.raises(ValueError):
        normalizar_run("sin-formato")
    with pytest.raises(ValueError):
        normalizar_run("")


def test_importacion_plantilla_e_idempotencia(db_session):
    usuario = db_session.query(Usuario).filter(Usuario.email == "utp@pme.cl").first()
    plantilla = generar_plantilla_csv()
    filas = leer_archivo(plantilla.encode("utf-8-sig"), "plantilla.csv")
    assert len(filas) == 3

    res = importar_appoderado(
        db_session,
        archivo_nombre="plantilla.csv",
        contenido=plantilla.encode("utf-8-sig"),
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res.errores == 0
    assert res.filas == 3
    assert res.cursos_nuevos == 2
    assert res.estudiantes_nuevos == 3
    assert res.apoderados_nuevos == 3
    assert res.matriculas_nuevas == 3
    assert res.relaciones_nuevas == 3

    curso_4a = db_session.query(Curso).filter(Curso.codigo_curso == "4A").first()
    assert curso_4a is not None and curso_4a.profesor_jefe_id == usuario.id
    curso_4b = db_session.query(Curso).filter(Curso.codigo_curso == "4B").first()
    assert curso_4b is not None and curso_4b.profesor_jefe_id is None

    res2 = importar_appoderado(
        db_session,
        archivo_nombre="plantilla.csv",
        contenido=plantilla.encode("utf-8-sig"),
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res2.errores == 0
    assert res2.total_nuevos == 0
    assert res2.total_actualizados == 0
    assert db_session.query(Estudiante).count() == 3
    assert db_session.query(Matricula).count() == 3
    assert db_session.query(LogImportacionAppoderado).count() == 2


def test_importacion_actualiza_registros_y_titular(db_session):
    usuario = db_session.query(Usuario).filter(Usuario.email == "utp@pme.cl").first()
    plantilla = generar_plantilla_csv()
    res1 = importar_appoderado(
        db_session,
        archivo_nombre="plantilla.csv",
        contenido=plantilla.encode("utf-8-sig"),
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res1.errores == 0

    modificada = plantilla.replace("Ana María", "Ana Actualizada").replace("REGULAR,1,SI,NO", "REGULAR,7,NO,SI")
    res2 = importar_appoderado(
        db_session,
        archivo_nombre="plantilla.csv",
        contenido=modificada.encode("utf-8-sig"),
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res2.errores == 0
    assert res2.estudiantes_actualizados == 1
    assert res2.matriculas_actualizadas == 1

    estudiante = db_session.query(Estudiante).filter(Estudiante.run == _run("12345678")).first()
    assert estudiante is not None and estudiante.nombres == "Ana Actualizada"
    matricula = (
        db_session.query(Matricula)
        .filter(Matricula.estudiante_id == estudiante.id, Matricula.anio_escolar_id == 1)
        .first()
    )
    assert matricula is not None
    assert matricula.numero_lista == 7
    assert matricula.es_prioritario_sep is False
    assert matricula.es_preferente_sep is True

    # Un nuevo apoderado titular reemplaza la titularidad del anterior.
    filas = [
        _fila_basica(run_apod=_run("44444444")),
    ]
    encabezados = [*REQUERIDAS, "es_titular", "parentesco", "numero_lista"]
    filas_con_titular = [[*filas[0], "SI", "Madre", "8"]]
    res3 = importar_appoderado(
        db_session,
        archivo_nombre="nuevo_titular.csv",
        contenido=_csv(encabezados, filas_con_titular),
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res3.errores == 0
    assert res3.apoderados_nuevos == 1
    assert res3.relaciones_nuevas == 1
    assert res3.relaciones_actualizadas == 1

    relaciones = (
        db_session.query(EstudianteApoderado)
        .filter(EstudianteApoderado.estudiante_id == estudiante.id)
        .join(Apoderado)
        .all()
    )
    titulares = [r for r in relaciones if r.es_titular]
    assert len(titulares) == 1
    assert titulares[0].apoderado.run == _run("44444444")


def test_errores_de_validacion_no_modifican_nomina(db_session):
    usuario = db_session.query(Usuario).filter(Usuario.email == "utp@pme.cl").first()

    # Faltan columnas obligatorias.
    res = importar_appoderado(
        db_session,
        archivo_nombre="incompleto.csv",
        contenido=_csv(["codigo_curso", "nivel"], [["4A", "4° Básico"]]),
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res.errores == 1
    assert "Faltan columnas obligatorias" in res.detalle_errores[0]
    assert db_session.query(Estudiante).count() == 0

    # RUN duplicado + RUN con DV inválido.
    filas = [
        _fila_basica(run_est=_run("12345678")),
        _fila_basica(run_est=_run("12345678")),
    ]
    res_dup = importar_appoderado(
        db_session,
        archivo_nombre="duplicado.csv",
        contenido=_csv(REQUERIDAS, filas),
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res_dup.errores == 1
    assert "duplicado" in res_dup.detalle_errores[0].lower()
    assert db_session.query(Estudiante).count() == 0

    filas_invalidas = [
        [*_fila_basica(), "31/02/2020", "abc", "quizas", "quizas", "0"],
    ]
    encabezados = [
        *REQUERIDAS,
        "fecha_nacimiento",
        "numero_lista",
        "es_prioritario_sep",
        "es_preferente_sep",
        "es_titular",
    ]
    res_inv = importar_appoderado(
        db_session,
        archivo_nombre="invalidos.csv",
        contenido=_csv(encabezados, filas_invalidas),
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res_inv.errores == 1
    mensaje = res_inv.detalle_errores[0]
    assert "Fecha inválida" in mensaje
    assert "Número entero inválido" in mensaje
    assert "es_prioritario_sep" in mensaje

    # Extensión no soportada y archivo vacío.
    res_ext = importar_appoderado(
        db_session,
        archivo_nombre="nomina.txt",
        contenido=b"contenido",
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res_ext.errores == 1
    assert "Formato no soportado" in res_ext.detalle_errores[0]
    with pytest.raises(ErrorArchivo):
        leer_archivo(b"", "vacio.csv")


def test_leer_e_importar_xlsx(db_session):
    usuario = db_session.query(Usuario).filter(Usuario.email == "utp@pme.cl").first()
    libro = Workbook()
    hoja = libro.active
    hoja.append(COLUMNAS_PLANTILLA)
    hoja.append(
        [
            "4A",
            "4° Básico",
            "A",
            _run("12345678"),
            "Ana María",
            "Pérez Soto",
            _run("11111111"),
            "Juan",
            "Pérez Rojas",
            date(2016, 3, 15),
            "REGULAR",
            1,
            "SI",
            "NO",
            "+56911111111",
            "juan.perez@example.cl",
            "Padre",
            "SI",
            "",
        ]
    )
    buffer = io.BytesIO()
    libro.save(buffer)
    contenido = buffer.getvalue()

    filas = leer_archivo(contenido, "nomina.xlsx")
    assert len(filas) == 1
    res = importar_appoderado(
        db_session,
        archivo_nombre="nomina.xlsx",
        contenido=contenido,
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res.errores == 0
    assert res.estudiantes_nuevos == 1
    estudiante = db_session.query(Estudiante).first()
    assert estudiante is not None and estudiante.fecha_nacimiento == date(2016, 3, 15)


def test_vista_nomina_y_filtros_utp(client):
    assert _login(client, "utp@pme.cl").status_code in (302, 303)
    r = client.get("/nomina")
    assert r.status_code == 200
    assert "Nómina (Appoderado)" in r.text
    assert "Importar Appoderado" in r.text
    assert "Condición SEP" in r.text

    # El formulario GET envía los selects vacíos cuando no hay filtros seleccionados.
    r = client.get(
        "/nomina",
        params={
            "curso_id": "",
            "nivel": "",
            "q_estudiante": "",
            "q_apoderado": "",
            "sep": "",
        },
    )
    assert r.status_code == 200
    assert "Nómina (Appoderado)" in r.text

    csrf = _csrf(client, "/nomina/importar")
    contenido = generar_plantilla_csv().encode("utf-8-sig")
    r = client.post(
        "/nomina/importar",
        data={"csrf_token": csrf},
        files={"archivo": ("nomina.csv", contenido, "text/csv")},
    )
    assert r.status_code == 200
    assert "Importación completada" in r.text
    assert "nomina.csv" in r.text
    assert "Historial de importaciones" in r.text

    r = client.get("/nomina")
    assert "Pérez Soto, Ana María" in r.text
    assert "Gómez Díaz, Luis" in r.text

    r = client.get("/nomina", params={"q_estudiante": "12345678"})
    assert "Pérez Soto, Ana María" in r.text
    assert "Gómez Díaz, Luis" not in r.text

    r = client.get("/nomina", params={"sep": "prioritario"})
    assert "Pérez Soto, Ana María" in r.text
    assert "Gómez Díaz, Luis" not in r.text

    r = client.get("/nomina", params={"q_apoderado": "11111111"})
    assert "Pérez Soto, Ana María" in r.text
    assert "Gómez Díaz, Luis" not in r.text

    r = client.get("/nomina/importar/plantilla")
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]
    assert "codigo_curso,nivel,letra" in r.text


def test_importar_con_errores_muestra_resumen_y_historial(client):
    assert _login(client, "utp@pme.cl").status_code in (302, 303)
    csrf = _csrf(client, "/nomina/importar")
    contenido = _csv(REQUERIDAS, [_fila_basica(run_est="12345678-0")])
    r = client.post(
        "/nomina/importar",
        data={"csrf_token": csrf},
        files={"archivo": ("con_error.csv", contenido, "text/csv")},
    )
    assert r.status_code == 200
    assert "No se importó el archivo" in r.text
    assert "dígito verificador inválido" in r.text
    assert "Historial de importaciones" in r.text
    assert "con_error.csv" in r.text

    r = client.get("/nomina")
    assert "No se encontraron estudiantes" in r.text


def test_nomina_solo_lectura_sostenedor(client):
    assert _login(client, "sostenedor@pme.cl").status_code in (302, 303)
    r = client.get("/nomina")
    assert r.status_code == 200
    assert "Importar Appoderado" not in r.text
    r = client.get("/nomina/importar")
    assert r.status_code == 403
    r = client.get("/nomina/importar/plantilla")
    assert r.status_code == 403


def test_importacion_rechaza_ano_cerrado_y_csrf_invalido(client, db_session):
    anio = db_session.get(AnioEscolar, 1)
    assert anio is not None
    anio.estado = EstadoAnio.CERRADO
    db_session.commit()

    assert _login(client, "utp@pme.cl").status_code in (302, 303)
    r = client.get("/nomina")
    assert r.status_code == 200
    assert "Importar Appoderado" not in r.text
    r = client.get("/nomina/importar")
    assert r.status_code == 403


def test_importacion_csrf_invalido(client):
    assert _login(client, "utp@pme.cl").status_code in (302, 303)
    contenido = generar_plantilla_csv().encode("utf-8-sig")
    r = client.post(
        "/nomina/importar",
        data={"csrf_token": "invalido"},
        files={"archivo": ("nomina.csv", contenido, "text/csv")},
    )
    assert r.status_code == 400


def test_csv_con_alias_y_punto_y_coma(db_session):
    usuario = db_session.query(Usuario).filter(Usuario.email == "utp@pme.cl").first()
    encabezados = [
        "Curso",
        "Nivel",
        "Letra",
        "RUN",
        "Nombres",
        "Apellidos",
        "RUN Apoderado",
        "Nombres Apoderado",
        "Apellidos Apoderado",
        "Teléfono",
        "Correo",
    ]
    fila = [
        "5A",
        "5° Básico",
        "A",
        _run("12345678"),
        "Elena",
        "Rojas Díaz",
        _run("11111111"),
        "Carlos",
        "Rojas Pérez",
        "+56944444444",
        "carlos@example.cl",
    ]
    contenido = (";".join(encabezados) + "\n" + ";".join(fila) + "\n").encode("latin-1")
    res = importar_appoderado(
        db_session,
        archivo_nombre="alias.csv",
        contenido=contenido,
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res.errores == 0
    assert res.estudiantes_nuevos == 1
    apoderado = db_session.query(Apoderado).first()
    assert apoderado is not None
    assert apoderado.telefono == "+56944444444"
    assert apoderado.email == "carlos@example.cl"


def test_importacion_actualiza_todos_los_campos(db_session):
    usuario = db_session.query(Usuario).filter(Usuario.email == "utp@pme.cl").first()
    plantilla = generar_plantilla_csv()
    assert (
        importar_appoderado(
            db_session,
            archivo_nombre="plantilla.csv",
            contenido=plantilla.encode("utf-8-sig"),
            establecimiento_id=1,
            anio_escolar_id=1,
            usuario=usuario,
        ).errores
        == 0
    )

    modificada = (
        plantilla.replace("4A,4° Básico,A", "4A,4° Básico,C")
        .replace("15/03/2016", "16/03/2016")
        .replace("REGULAR,1,SI,NO", "RETIRADO,9,NO,SI")
        .replace("+56911111111", "+56999999999")
    )
    res = importar_appoderado(
        db_session,
        archivo_nombre="plantilla.csv",
        contenido=modificada.encode("utf-8-sig"),
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res.errores == 0
    assert res.cursos_actualizados == 1
    assert res.estudiantes_actualizados == 1
    assert res.apoderados_actualizados == 1
    assert res.matriculas_actualizadas == 1

    curso = db_session.query(Curso).filter(Curso.codigo_curso == "4A").first()
    assert curso is not None and curso.letra == "C"
    estudiante = db_session.query(Estudiante).filter(Estudiante.run == _run("12345678")).first()
    assert estudiante is not None
    assert estudiante.fecha_nacimiento == date(2016, 3, 16)
    assert estudiante.estado_matricula == "RETIRADO"
    apoderado = db_session.query(Apoderado).filter(Apoderado.run == _run("11111111")).first()
    assert apoderado is not None and apoderado.telefono == "+56999999999"


def test_archivo_sin_filas_y_xlsx_invalido(db_session):
    usuario = db_session.query(Usuario).filter(Usuario.email == "utp@pme.cl").first()
    with pytest.raises(ErrorArchivo):
        leer_archivo(_csv(REQUERIDAS, []), "vacio_filas.csv")

    res = importar_appoderado(
        db_session,
        archivo_nombre="roto.xlsx",
        contenido=b"esto no es un xlsx",
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res.errores == 1
    assert "No se pudo leer el archivo XLSX" in res.detalle_errores[0]


def test_importacion_acepta_fechas_formato_excel(db_session):
    usuario = db_session.query(Usuario).filter(Usuario.email == "utp@pme.cl").first()
    encabezados = [*REQUERIDAS, "fecha_nacimiento"]
    fila_1 = [*_fila_basica(codigo="4C", letra="C"), "3/15/2016"]
    fila_2 = [
        *_fila_basica(
            codigo="4C",
            letra="C",
            run_est=_run("23456789"),
            run_apod=_run("22222222"),
        ),
        "5/20/2016",
    ]
    res = importar_appoderado(
        db_session,
        archivo_nombre="plantilla_appoderado.csv",
        contenido=_csv(encabezados, [fila_1, fila_2]),
        establecimiento_id=1,
        anio_escolar_id=1,
        usuario=usuario,
    )
    assert res.errores == 0
    assert res.estudiantes_nuevos == 2
    curso = db_session.query(Curso).filter(Curso.codigo_curso == "4C").first()
    assert curso is not None and curso.letra == "C"
    est1 = db_session.query(Estudiante).filter(Estudiante.run == _run("12345678")).first()
    est2 = db_session.query(Estudiante).filter(Estudiante.run == _run("23456789")).first()
    assert est1 is not None and est1.fecha_nacimiento == date(2016, 3, 15)
    assert est2 is not None and est2.fecha_nacimiento == date(2016, 5, 20)
