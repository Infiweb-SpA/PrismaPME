"""Pruebas de las agregaciones comparativas (T4.3)."""

from __future__ import annotations

import json

from conftest import cabecera_de, crear_usuario_en_bd, fabrica_de
from fastapi.testclient import TestClient

from prismapme.application import pme
from prismapme.domain.nucleo.rut import calcular_dv
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

BASE = "/api/establecimientos"


def _rut(numero: int) -> str:
    cuerpo = f"{numero:08d}"
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _crear_dia(
    cliente: TestClient,
    est: str,
    anio: str,
    estudiante: str,
    hito: str,
    *,
    global_: float | None = None,
    indicadores: list[dict] | None = None,
) -> None:
    cuerpo: dict[str, object] = {
        "anio_escolar_id": anio,
        "estudiante_id": estudiante,
        "hito": hito,
    }
    if global_ is not None:
        cuerpo["puntaje_global"] = global_
    if indicadores is not None:
        cuerpo["indicadores"] = indicadores
    respuesta = cliente.post(f"{BASE}/{est}/resultados-dia", json=cuerpo)
    assert respuesta.status_code == 201, respuesta.text


def _importar_registros(cliente: TestClient, est: str, anio: str, runs: list[str]) -> None:
    filas = [
        ["RUN", "Periodo", "Ramo", "Nota", "Asistencia"],
        [runs[0], "Semestre 1", "Matemática", "5,0", "90"],
        [runs[0], "Semestre 1", "Lenguaje", "7,0", "80"],
        [runs[0], "Semestre 2", "Matemática", "6,0", "96"],
        [runs[1], "Semestre 1", "Matemática", "4,0", "80"],
        [runs[2], "Semestre 1", "Matemática", "6,5", "100"],
    ]
    contenido = ("\n".join(";".join(fila) for fila in filas) + "\n").encode("utf-8")
    mapeo = {
        "run": "RUN",
        "periodo": "Periodo",
        "asignatura": "Ramo",
        "nota": "Nota",
        "asistencia": "Asistencia",
    }
    respuesta = cliente.post(
        f"{BASE}/{est}/importaciones",
        files={"archivo": ("appoderado.csv", contenido, "text/csv")},
        data={"anio_escolar_id": anio, "mapeo": json.dumps(mapeo)},
    )
    assert respuesta.status_code == 201, respuesta.text
    assert respuesta.json()["registros_creados"] == 5


def _evaluar_habilidades(
    cliente: TestClient, est: str, anio: str, primero: str, segundo: str
) -> None:
    with UnitOfWork(fabrica_de(cliente)) as uow:
        pme.sembrar_catalogo(uow)
    assert (
        cliente.post(
            f"{BASE}/{est}/pme/estandares",
            json={"anio_escolar_id": anio, "codigo": "8.2"},
        ).status_code
        == 201
    )
    accion = cliente.post(
        f"{BASE}/{est}/pme/acciones",
        json={
            "anio_escolar_id": anio,
            "codigo_estandar": "8.2",
            "nombre": "Taller de comparativas",
            "meta": "Meta",
            "responsable": "UTP",
        },
    ).json()["id"]
    taller = cliente.post(
        f"{BASE}/{est}/talleres",
        json={
            "anio_escolar_id": anio,
            "accion_pme_id": accion,
            "tipo": "TALLER",
            "nombre": "Taller de lectura",
        },
    ).json()["id"]
    instrumento = cliente.post(
        f"{BASE}/{est}/talleres/{taller}/instrumentos",
        json={"nombre": "Checklist", "tipo": "CHECKLIST"},
    ).json()
    version = instrumento["versiones"][0]["id"]
    assert (
        cliente.put(
            f"{BASE}/{est}/instrumentos/{instrumento['id']}/versiones/{version}",
            json={
                "criterios": [
                    {"nombre": "Participa", "puntaje_maximo": 10, "niveles": []}
                ]
            },
        ).status_code
        == 200
    )
    assert (
        cliente.post(
            f"{BASE}/{est}/instrumentos/{instrumento['id']}/versiones/{version}/enviar-revision"
        ).status_code
        == 200
    )
    assert (
        cliente.post(
            f"{BASE}/{est}/instrumentos/{instrumento['id']}/versiones/{version}/revisar",
            json={"resultado": "VALIDADO"},
        ).status_code
        == 200
    )
    criterio = cliente.get(
        f"{BASE}/{est}/instrumentos/{instrumento['id']}/versiones/{version}"
    ).json()["criterios"][0]["id"]
    evaluacion = cliente.post(
        f"{BASE}/{est}/talleres/{taller}/evaluaciones",
        json={"version_id": version},
    ).json()["id"]
    for estudiante, puntaje in ((primero, 8), (segundo, 5)):
        respuesta = cliente.post(
            f"{BASE}/{est}/evaluaciones/{evaluacion}/estudiantes",
            json={
                "estudiante_id": estudiante,
                "resultados": [{"criterio_id": criterio, "puntaje": puntaje}],
            },
        )
        assert respuesta.status_code == 201, respuesta.text


def _preparar(cliente: TestClient, nombre: str = "Liceo Comparativas") -> dict[str, object]:
    est = cliente.post("/api/establecimientos", json={"nombre": nombre}).json()["id"]
    anio = cliente.post(f"{BASE}/{est}/anios", json={"nombre": "2026"}).json()["id"]
    assert cliente.post(f"{BASE}/{est}/anios/{anio}/activar").status_code == 200

    curso_5a = cliente.post(
        f"{BASE}/{est}/cursos",
        json={"anio_escolar_id": anio, "nombre": "5° Básico A", "nivel": "5° Básico"},
    ).json()["id"]
    curso_5b = cliente.post(
        f"{BASE}/{est}/cursos",
        json={"anio_escolar_id": anio, "nombre": "5° Básico B", "nivel": "5° Básico"},
    ).json()["id"]
    curso_8a = cliente.post(
        f"{BASE}/{est}/cursos",
        json={"anio_escolar_id": anio, "nombre": "8° Básico A", "nivel": "8° Básico"},
    ).json()["id"]

    primero = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso_5a,
            "run": _rut(20_400_001),
            "nombres": "Ana",
            "apellidos": "Pérez",
        },
    ).json()["id"]
    segundo = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso_5a,
            "run": _rut(20_400_002),
            "nombres": "Bruno",
            "apellidos": "Soto",
        },
    ).json()["id"]
    tercero = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso_5b,
            "run": _rut(20_400_003),
            "nombres": "Carla",
            "apellidos": "Rojas",
        },
    ).json()["id"]
    cuarto = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso_8a,
            "run": _rut(20_400_004),
            "nombres": "Diego",
            "apellidos": "Muñoz",
        },
    ).json()["id"]

    _crear_dia(
        cliente,
        est,
        anio,
        primero,
        "INICIAL",
        global_=50,
        indicadores=[
            {"nombre": "Lectura", "puntaje": 40},
            {"nombre": "Matemática", "puntaje": 60},
        ],
    )
    _crear_dia(cliente, est, anio, primero, "INTERMEDIO", global_=60)
    _crear_dia(
        cliente,
        est,
        anio,
        primero,
        "FINAL",
        global_=75,
        indicadores=[{"nombre": "Lectura", "puntaje": 80}],
    )
    _crear_dia(cliente, est, anio, segundo, "INICIAL", global_=70)
    _crear_dia(cliente, est, anio, segundo, "FINAL", global_=65)
    _crear_dia(
        cliente,
        est,
        anio,
        tercero,
        "INTERMEDIO",
        indicadores=[{"nombre": "Lectura", "puntaje": 55}],
    )
    _crear_dia(cliente, est, anio, tercero, "FINAL", global_=80)
    _crear_dia(cliente, est, anio, cuarto, "INICIAL", global_=90)
    _crear_dia(cliente, est, anio, cuarto, "INTERMEDIO", global_=85)
    _crear_dia(cliente, est, anio, cuarto, "FINAL", global_=95)

    _importar_registros(
        cliente,
        est,
        anio,
        [_rut(20_400_001), _rut(20_400_002), _rut(20_400_003)],
    )
    _evaluar_habilidades(cliente, est, anio, primero, segundo)
    return {
        "est": est,
        "anio": anio,
        "curso_5a": curso_5a,
        "curso_5b": curso_5b,
        "curso_8a": curso_8a,
        "primero": primero,
        "segundo": segundo,
        "tercero": tercero,
        "cuarto": cuarto,
    }


def _usuario_con_rol(
    cliente: TestClient, establecimiento: str, correo: str, rol: str
) -> dict[str, str]:
    usuario = crear_usuario_en_bd(
        cliente, nombre=rol.title(), correo=correo, clave="clave12345"
    )
    assert (
        cliente.post(
            f"{BASE}/{establecimiento}/usuarios/{usuario}/roles", json={"rol": rol}
        ).status_code
        == 204
    )
    return cabecera_de(cliente, correo, "clave12345")


def test_comparativa_estudiante_vs_si_mismo(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]

    respuesta = cliente_bd.get(
        f"{BASE}/{est}/comparativas/estudiante/{datos['primero']}",
        params={"anio_escolar_id": anio},
    )
    assert respuesta.status_code == 200, respuesta.text
    cuerpo = respuesta.json()
    assert cuerpo["run"] == _rut(20_400_001)
    assert cuerpo["curso"] == "5° Básico A"
    assert [item["hito"] for item in cuerpo["hitos"]] == [
        "INICIAL",
        "INTERMEDIO",
        "FINAL",
    ]
    assert [item["puntaje_global"] for item in cuerpo["hitos"]] == [50.0, 60.0, 75.0]
    assert cuerpo["hitos"][0]["indicadores"] == [
        {"nombre": "Lectura", "puntaje": 40.0},
        {"nombre": "Matemática", "puntaje": 60.0},
    ]
    assert cuerpo["hitos"][2]["indicadores"] == [
        {"nombre": "Lectura", "puntaje": 80.0}
    ]
    assert [
        (tramo["desde"], tramo["hasta"], tramo["variacion"], tramo["tendencia"])
        for tramo in cuerpo["tramos"]
    ] == [
        ("INICIAL", "INTERMEDIO", 10.0, "MEJORA"),
        ("INTERMEDIO", "FINAL", 15.0, "MEJORA"),
    ]
    assert cuerpo["variacion_total"] == 25.0
    assert cuerpo["tendencia_total"] == "MEJORA"

    academico = cuerpo["academico"]
    assert academico["registros"] == 3
    assert academico["promedio_notas"] == 6.0
    assert academico["promedio_asistencia"] == 88.67
    assert [
        (
            periodo["periodo"],
            periodo["registros"],
            periodo["promedio_notas"],
            periodo["promedio_asistencia"],
        )
        for periodo in academico["periodos"]
    ] == [
        ("Semestre 1", 2, 6.0, 85.0),
        ("Semestre 2", 1, 6.0, 96.0),
    ]
    assert cuerpo["habilidades"] == {"promedio_logro": 80.0, "evaluaciones": 1}

    segundo = cliente_bd.get(
        f"{BASE}/{est}/comparativas/estudiante/{datos['segundo']}",
        params={"anio_escolar_id": anio},
    ).json()
    assert [item["con_resultado"] for item in segundo["hitos"]] == [True, False, True]
    assert [item["puntaje_global"] for item in segundo["hitos"]] == [70.0, None, 65.0]
    assert [tramo["tendencia"] for tramo in segundo["tramos"]] == [
        "SIN_DATOS",
        "SIN_DATOS",
    ]
    assert segundo["variacion_total"] == -5.0
    assert segundo["tendencia_total"] == "DESCENSO"
    assert segundo["academico"] == {
        "periodos": [
            {
                "periodo": "Semestre 1",
                "registros": 1,
                "promedio_notas": 4.0,
                "promedio_asistencia": 80.0,
            }
        ],
        "promedio_notas": 4.0,
        "promedio_asistencia": 80.0,
        "registros": 1,
    }
    assert segundo["habilidades"] == {"promedio_logro": 50.0, "evaluaciones": 1}

    cuarto = cliente_bd.get(
        f"{BASE}/{est}/comparativas/estudiante/{datos['cuarto']}",
        params={"anio_escolar_id": anio},
    ).json()
    assert cuarto["variacion_total"] == 5.0
    assert cuarto["tendencia_total"] == "MEJORA"
    assert [tramo["variacion"] for tramo in cuarto["tramos"]] == [-5.0, 10.0]
    assert cuarto["academico"] == {
        "periodos": [],
        "promedio_notas": None,
        "promedio_asistencia": None,
        "registros": 0,
    }
    assert cuarto["habilidades"] == {"promedio_logro": None, "evaluaciones": 0}


def test_comparativa_curso_vs_curso(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    respuesta = cliente_bd.get(
        f"{BASE}/{est}/comparativas/cursos", params={"anio_escolar_id": anio}
    )
    assert respuesta.status_code == 200, respuesta.text
    cursos = {fila["curso"]: fila for fila in respuesta.json()}
    assert list(cursos) == ["5° Básico A", "5° Básico B", "8° Básico A"]

    curso_a = cursos["5° Básico A"]
    assert curso_a["nivel"] == "5° Básico"
    assert curso_a["total_estudiantes"] == 2
    assert curso_a["hitos"][0] == {
        "hito": "INICIAL",
        "con_resultado": 2,
        "promedio_global": 60.0,
        "minimo_global": 50.0,
        "maximo_global": 70.0,
        "distribucion": {"bajo": 0, "medio": 1, "alto": 1},
        "indicadores": [
            {"nombre": "Lectura", "promedio": 40.0, "cantidad": 1},
            {"nombre": "Matemática", "promedio": 60.0, "cantidad": 1},
        ],
    }
    assert curso_a["hitos"][1]["con_resultado"] == 1
    assert curso_a["hitos"][1]["promedio_global"] == 60.0
    assert curso_a["hitos"][2]["promedio_global"] == 70.0
    assert curso_a["hitos"][2]["minimo_global"] == 65.0
    assert curso_a["hitos"][2]["maximo_global"] == 75.0
    assert curso_a["hitos"][2]["distribucion"] == {"bajo": 0, "medio": 1, "alto": 1}
    assert curso_a["hitos"][2]["indicadores"] == [
        {"nombre": "Lectura", "promedio": 80.0, "cantidad": 1}
    ]
    assert curso_a["academico"] == {
        "registros": 4,
        "promedio_notas": 5.5,
        "promedio_asistencia": 86.5,
    }
    assert curso_a["habilidades"] == {"evaluaciones": 2, "promedio_logro": 65.0}

    curso_b = cursos["5° Básico B"]
    assert curso_b["total_estudiantes"] == 1
    assert curso_b["hitos"][0] == {
        "hito": "INICIAL",
        "con_resultado": 0,
        "promedio_global": None,
        "minimo_global": None,
        "maximo_global": None,
        "distribucion": {"bajo": 0, "medio": 0, "alto": 0},
        "indicadores": [],
    }
    assert curso_b["hitos"][1]["con_resultado"] == 1
    assert curso_b["hitos"][1]["promedio_global"] is None
    assert curso_b["hitos"][1]["indicadores"] == [
        {"nombre": "Lectura", "promedio": 55.0, "cantidad": 1}
    ]
    assert curso_b["hitos"][2]["promedio_global"] == 80.0
    assert curso_b["hitos"][2]["distribucion"] == {"bajo": 0, "medio": 0, "alto": 1}
    assert curso_b["academico"] == {
        "registros": 1,
        "promedio_notas": 6.5,
        "promedio_asistencia": 100.0,
    }
    assert curso_b["habilidades"] == {"evaluaciones": 0, "promedio_logro": None}

    curso_8a = cursos["8° Básico A"]
    assert [hito["promedio_global"] for hito in curso_8a["hitos"]] == [
        90.0,
        85.0,
        95.0,
    ]
    assert curso_8a["academico"] == {
        "registros": 0,
        "promedio_notas": None,
        "promedio_asistencia": None,
    }
    assert curso_8a["habilidades"] == {"evaluaciones": 0, "promedio_logro": None}


def test_comparativa_nivel_vs_nivel(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    respuesta = cliente_bd.get(
        f"{BASE}/{est}/comparativas/niveles", params={"anio_escolar_id": anio}
    )
    assert respuesta.status_code == 200, respuesta.text
    niveles = {fila["nivel"]: fila for fila in respuesta.json()}
    assert list(niveles) == ["5° Básico", "8° Básico"]

    nivel_5 = niveles["5° Básico"]
    assert nivel_5["cursos"] == ["5° Básico A", "5° Básico B"]
    assert nivel_5["total_estudiantes"] == 3
    assert nivel_5["hitos"][0]["con_resultado"] == 2
    assert nivel_5["hitos"][0]["promedio_global"] == 60.0
    assert nivel_5["hitos"][1]["con_resultado"] == 2
    assert nivel_5["hitos"][1]["promedio_global"] == 60.0
    assert nivel_5["hitos"][1]["indicadores"] == [
        {"nombre": "Lectura", "promedio": 55.0, "cantidad": 1}
    ]
    assert nivel_5["hitos"][2]["con_resultado"] == 3
    assert nivel_5["hitos"][2]["promedio_global"] == 73.33
    assert nivel_5["hitos"][2]["minimo_global"] == 65.0
    assert nivel_5["hitos"][2]["maximo_global"] == 80.0
    assert nivel_5["hitos"][2]["distribucion"] == {
        "bajo": 0,
        "medio": 1,
        "alto": 2,
    }
    assert nivel_5["academico"] == {
        "registros": 5,
        "promedio_notas": 5.7,
        "promedio_asistencia": 89.2,
    }
    assert nivel_5["habilidades"] == {"evaluaciones": 2, "promedio_logro": 65.0}

    nivel_8 = niveles["8° Básico"]
    assert nivel_8["cursos"] == ["8° Básico A"]
    assert nivel_8["total_estudiantes"] == 1
    assert [hito["promedio_global"] for hito in nivel_8["hitos"]] == [
        90.0,
        85.0,
        95.0,
    ]


def test_nivel_sin_definir_permisos_y_aislamiento(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd, "Liceo A")
    est, anio = datos["est"], datos["anio"]
    sin_nivel = cliente_bd.post(
        f"{BASE}/{est}/cursos",
        json={"anio_escolar_id": anio, "nombre": "Curso sin nivel"},
    )
    assert sin_nivel.status_code == 201, sin_nivel.text

    docente = _usuario_con_rol(cliente_bd, est, "docente.comp@liceo.cl", "DOCENTE")
    utp = _usuario_con_rol(cliente_bd, est, "utp.comp@liceo.cl", "UTP")
    psicosocial = _usuario_con_rol(
        cliente_bd, est, "psico.comp@liceo.cl", "PSICOSOCIAL"
    )
    for ruta in (
        f"{BASE}/{est}/comparativas/cursos?anio_escolar_id={anio}",
        f"{BASE}/{est}/comparativas/niveles?anio_escolar_id={anio}",
        f"{BASE}/{est}/comparativas/estudiante/{datos['primero']}?anio_escolar_id={anio}",
    ):
        assert cliente_bd.get(ruta, headers=docente).status_code == 200
        assert cliente_bd.get(ruta, headers=utp).status_code == 200
        assert cliente_bd.get(ruta, headers=psicosocial).status_code == 403

    niveles = cliente_bd.get(
        f"{BASE}/{est}/comparativas/niveles",
        params={"anio_escolar_id": anio},
        headers=docente,
    ).json()
    sin = next(fila for fila in niveles if fila["nivel"] == "Sin nivel")
    assert sin["cursos"] == ["Curso sin nivel"]
    assert sin["total_estudiantes"] == 0
    assert sin["hitos"][0] == {
        "hito": "INICIAL",
        "con_resultado": 0,
        "promedio_global": None,
        "minimo_global": None,
        "maximo_global": None,
        "distribucion": {"bajo": 0, "medio": 0, "alto": 0},
        "indicadores": [],
    }

    otro = _preparar(cliente_bd, "Liceo B")
    est_b, anio_b = otro["est"], otro["anio"]
    assert (
        cliente_bd.get(
            f"{BASE}/{est_b}/comparativas/cursos", params={"anio_escolar_id": anio}
        ).status_code
        == 404
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{est}/comparativas/estudiante/{datos['primero']}",
            params={"anio_escolar_id": anio_b},
        ).status_code
        == 404
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{est}/comparativas/estudiante/{otro['primero']}",
            params={"anio_escolar_id": anio},
        ).status_code
        == 404
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{est}/comparativas/niveles",
            params={"anio_escolar_id": "no-existe"},
        ).status_code
        == 404
    )
