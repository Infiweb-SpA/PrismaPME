"""Pruebas de asistencia QR y evaluación con % de logro (T3.4)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd, fabrica_de
from fastapi.testclient import TestClient

from prismapme.application import pme
from prismapme.domain.nucleo.rut import calcular_dv
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

BASE = "/api/establecimientos"


def _rut(numero: int) -> str:
    cuerpo = f"{numero:08d}"
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _preparar(cliente: TestClient) -> dict[str, object]:
    with UnitOfWork(fabrica_de(cliente)) as uow:
        pme.sembrar_catalogo(uow)
    est = cliente.post("/api/establecimientos", json={"nombre": "Liceo T3.4"}).json()["id"]
    anio = cliente.post(f"{BASE}/{est}/anios", json={"nombre": "2026"}).json()["id"]
    assert cliente.post(f"{BASE}/{est}/anios/{anio}/activar").status_code == 200
    assert cliente.post(
        f"{BASE}/{est}/pme/estandares",
        json={"anio_escolar_id": anio, "codigo": "8.2"},
    ).status_code == 201
    accion = cliente.post(
        f"{BASE}/{est}/pme/acciones",
        json={
            "anio_escolar_id": anio,
            "codigo_estandar": "8.2",
            "nombre": "Acción de prueba",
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
            "nombre": "Taller de teatro",
        },
    ).json()["id"]
    curso = cliente.post(
        f"{BASE}/{est}/cursos",
        json={"anio_escolar_id": anio, "nombre": "1° Medio A"},
    ).json()["id"]
    estudiante = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": _rut(20_100_001),
            "nombres": "Ana",
            "apellidos": "Pérez",
        },
    ).json()["id"]
    segundo = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": _rut(20_100_002),
            "nombres": "Bruno",
            "apellidos": "Soto",
        },
    ).json()["id"]

    checklist = _version_validada(
        cliente,
        est,
        taller,
        "Checklist de taller",
        "CHECKLIST",
        {
            "criterios": [
                {"nombre": "Participa", "puntaje_maximo": 10, "niveles": []},
                {"nombre": "Colabora", "puntaje_maximo": 5, "niveles": []},
            ]
        },
    )
    rubrica = _version_validada(
        cliente,
        est,
        taller,
        "Rúbrica de expresión",
        "RUBRICA",
        {
            "criterios": [
                {
                    "nombre": "Expresión oral",
                    "puntaje_maximo": 3,
                    "niveles": [
                        {"nombre": "Logrado", "puntaje": 3},
                        {"nombre": "En desarrollo", "puntaje": 2},
                        {"nombre": "Inicial", "puntaje": 0},
                    ],
                }
            ]
        },
    )
    return {
        "est": est,
        "anio": anio,
        "taller": taller,
        "estudiante": estudiante,
        "segundo": segundo,
        "checklist": checklist,
        "rubrica": rubrica,
    }


def _version_validada(
    cliente: TestClient,
    est: str,
    taller: str,
    nombre: str,
    tipo: str,
    definicion: dict,
) -> dict[str, object]:
    instrumento = cliente.post(
        f"{BASE}/{est}/talleres/{taller}/instrumentos",
        json={"nombre": nombre, "tipo": tipo},
    ).json()
    version = instrumento["versiones"][0]["id"]
    assert cliente.put(
        f"{BASE}/{est}/instrumentos/{instrumento['id']}/versiones/{version}",
        json=definicion,
    ).status_code == 200
    assert cliente.post(
        f"{BASE}/{est}/instrumentos/{instrumento['id']}/versiones/{version}/enviar-revision"
    ).status_code == 200
    revisada = cliente.post(
        f"{BASE}/{est}/instrumentos/{instrumento['id']}/versiones/{version}/revisar",
        json={"resultado": "VALIDADO"},
    )
    assert revisada.status_code == 200, revisada.text
    criterios = cliente.get(
        f"{BASE}/{est}/instrumentos/{instrumento['id']}/versiones/{version}"
    ).json()["criterios"]
    return {
        "instrumento_id": instrumento["id"],
        "version_id": version,
        "criterios": criterios,
    }


def _crear_evaluacion(
    cliente: TestClient, est: str, taller: str, version: str, headers: dict[str, str] | None = None
):
    return cliente.post(
        f"{BASE}/{est}/talleres/{taller}/evaluaciones",
        json={"version_id": version, "fecha": "2026-05-10"},
        headers=headers,
    )


def _evaluar(
    cliente: TestClient,
    est: str,
    evaluacion: str,
    estudiante: str,
    resultados: list[dict],
    headers: dict[str, str] | None = None,
):
    return cliente.post(
        f"{BASE}/{est}/evaluaciones/{evaluacion}/estudiantes",
        json={"estudiante_id": estudiante, "resultados": resultados},
        headers=headers,
    )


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


def test_evaluar_checklist_calcula_porcentaje(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, taller = str(datos["est"]), str(datos["taller"])
    checklist = datos["checklist"]
    assert isinstance(checklist, dict)
    criterios = checklist["criterios"]
    assert isinstance(criterios, list)

    evaluacion = _crear_evaluacion(cliente_bd, est, taller, str(checklist["version_id"]))
    assert evaluacion.status_code == 201, evaluacion.text

    resultado = _evaluar(
        cliente_bd,
        est,
        evaluacion.json()["id"],
        str(datos["estudiante"]),
        [
            {"criterio_id": criterios[0]["id"], "puntaje": 8},
            {"criterio_id": criterios[1]["id"], "puntaje": 5},
        ],
    )
    assert resultado.status_code == 201, resultado.text
    cuerpo = resultado.json()
    assert cuerpo["puntaje_total"] == 13
    assert cuerpo["puntaje_maximo"] == 15
    assert cuerpo["porcentaje_logro"] == 86.67
    assert cuerpo["run"] == _rut(20_100_001)

    detalle = cliente_bd.get(f"{BASE}/{est}/evaluaciones/{evaluacion.json()['id']}")
    assert detalle.status_code == 200
    assert detalle.json()["resultados"][0]["porcentaje_logro"] == 86.67

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": est}
        ).json()
    }
    assert {"evaluacion.creada", "evaluacion.estudiante.registrado"} <= acciones


def test_evaluar_rubrica_con_niveles(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, taller = str(datos["est"]), str(datos["taller"])
    rubrica = datos["rubrica"]
    assert isinstance(rubrica, dict)
    criterios = rubrica["criterios"]
    assert isinstance(criterios, list)
    niveles = criterios[0]["niveles"]

    evaluacion = _crear_evaluacion(cliente_bd, est, taller, str(rubrica["version_id"]))
    assert evaluacion.status_code == 201, evaluacion.text
    resultado = _evaluar(
        cliente_bd,
        est,
        evaluacion.json()["id"],
        str(datos["estudiante"]),
        [
            {
                "criterio_id": criterios[0]["id"],
                "nivel_id": niveles[1]["id"],
            }
        ],
    )
    assert resultado.status_code == 201, resultado.text
    cuerpo = resultado.json()
    assert cuerpo["puntaje_total"] == 2
    assert cuerpo["puntaje_maximo"] == 3
    assert cuerpo["porcentaje_logro"] == 66.67


def test_exige_version_validada_y_sin_duplicados(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, taller, anio = str(datos["est"]), str(datos["taller"]), str(datos["anio"])
    checklist = datos["checklist"]
    assert isinstance(checklist, dict)
    criterios = checklist["criterios"]

    borrador = cliente_bd.post(
        f"{BASE}/{est}/talleres/{taller}/instrumentos",
        json={"nombre": "Sin validar", "tipo": "CHECKLIST"},
    ).json()
    sin_validar = _crear_evaluacion(
        cliente_bd, est, taller, borrador["versiones"][0]["id"]
    )
    assert sin_validar.status_code == 409
    assert "VALIDADA" in sin_validar.json()["detail"]

    evaluacion = _crear_evaluacion(
        cliente_bd, est, taller, str(checklist["version_id"])
    ).json()
    repetida = _crear_evaluacion(cliente_bd, est, taller, str(checklist["version_id"]))
    assert repetida.status_code == 409

    assert _evaluar(
        cliente_bd,
        est,
        evaluacion["id"],
        str(datos["estudiante"]),
        [
            {"criterio_id": criterios[0]["id"], "puntaje": 5},
            {"criterio_id": criterios[1]["id"], "puntaje": 5},
        ],
    ).status_code == 201
    otra_vez = _evaluar(
        cliente_bd,
        est,
        evaluacion["id"],
        str(datos["estudiante"]),
        [
            {"criterio_id": criterios[0]["id"], "puntaje": 5},
            {"criterio_id": criterios[1]["id"], "puntaje": 5},
        ],
    )
    assert otra_vez.status_code == 409
    assert anio


def test_validaciones_de_resultados(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, taller = str(datos["est"]), str(datos["taller"])
    checklist = datos["checklist"]
    rubrica = datos["rubrica"]
    assert isinstance(checklist, dict) and isinstance(rubrica, dict)
    cc = checklist["criterios"]
    cr = rubrica["criterios"]

    evaluacion_c = _crear_evaluacion(
        cliente_bd, est, taller, str(checklist["version_id"])
    ).json()
    evaluacion_r = _crear_evaluacion(
        cliente_bd, est, taller, str(rubrica["version_id"])
    ).json()

    faltan = _evaluar(
        cliente_bd, est, evaluacion_c["id"], str(datos["estudiante"]),
        [{"criterio_id": cc[0]["id"], "puntaje": 5}],
    )
    ajeno = _evaluar(
        cliente_bd, est, evaluacion_c["id"], str(datos["estudiante"]),
        [
            {"criterio_id": cc[0]["id"], "puntaje": 5},
            {"criterio_id": "otro", "puntaje": 5},
        ],
    )
    excedido = _evaluar(
        cliente_bd, est, evaluacion_c["id"], str(datos["estudiante"]),
        [
            {"criterio_id": cc[0]["id"], "puntaje": 11},
            {"criterio_id": cc[1]["id"], "puntaje": 5},
        ],
    )
    con_nivel = _evaluar(
        cliente_bd, est, evaluacion_c["id"], str(datos["estudiante"]),
        [
            {"criterio_id": cc[0]["id"], "puntaje": 5, "nivel_id": "x"},
            {"criterio_id": cc[1]["id"], "puntaje": 5},
        ],
    )
    sin_nivel = _evaluar(
        cliente_bd, est, evaluacion_r["id"], str(datos["estudiante"]),
        [{"criterio_id": cr[0]["id"], "puntaje": 2}],
    )
    nivel_ajeno = _evaluar(
        cliente_bd, est, evaluacion_r["id"], str(datos["estudiante"]),
        [{"criterio_id": cr[0]["id"], "nivel_id": "nivel-ajeno"}],
    )
    repetido = _evaluar(
        cliente_bd, est, evaluacion_r["id"], str(datos["estudiante"]),
        [
            {"criterio_id": cr[0]["id"], "nivel_id": cr[0]["niveles"][0]["id"]},
            {"criterio_id": cr[0]["id"], "nivel_id": cr[0]["niveles"][1]["id"]},
        ],
    )

    for respuesta in (faltan, ajeno, excedido, con_nivel, sin_nivel, nivel_ajeno, repetido):
        assert respuesta.status_code == 422, respuesta.text


def test_estudiante_de_otro_establecimiento_es_404(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, taller = str(datos["est"]), str(datos["taller"])
    checklist = datos["checklist"]
    assert isinstance(checklist, dict)
    evaluacion = _crear_evaluacion(
        cliente_bd, est, taller, str(checklist["version_id"])
    ).json()

    # Estudiante creado en otro establecimiento.
    otro = _preparar(cliente_bd)
    resultado = _evaluar(
        cliente_bd,
        est,
        evaluacion["id"],
        str(otro["estudiante"]),
        [
            {"criterio_id": checklist["criterios"][0]["id"], "puntaje": 1},
            {"criterio_id": checklist["criterios"][1]["id"], "puntaje": 1},
        ],
    )
    assert resultado.status_code == 404


def test_anio_cerrado_bloquea_evaluaciones(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, taller, anio = str(datos["est"]), str(datos["taller"]), str(datos["anio"])
    checklist = datos["checklist"]
    assert isinstance(checklist, dict)
    evaluacion = _crear_evaluacion(
        cliente_bd, est, taller, str(checklist["version_id"])
    ).json()
    assert cliente_bd.post(f"{BASE}/{est}/anios/{anio}/cerrar").status_code == 200

    bloqueado = _evaluar(
        cliente_bd,
        est,
        evaluacion["id"],
        str(datos["estudiante"]),
        [
            {"criterio_id": checklist["criterios"][0]["id"], "puntaje": 1},
            {"criterio_id": checklist["criterios"][1]["id"], "puntaje": 1},
        ],
    )
    assert bloqueado.status_code == 409
    assert cliente_bd.get(
        f"{BASE}/{est}/talleres/{taller}/evaluaciones"
    ).json().__len__() == 1


def test_evaluacion_aislada_por_establecimiento(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, taller = str(datos["est"]), str(datos["taller"])
    checklist = datos["checklist"]
    assert isinstance(checklist, dict)
    evaluacion = _crear_evaluacion(
        cliente_bd, est, taller, str(checklist["version_id"])
    ).json()
    b = cliente_bd.post("/api/establecimientos", json={"nombre": "Liceo B"}).json()["id"]

    assert cliente_bd.get(
        f"{BASE}/{b}/evaluaciones/{evaluacion['id']}"
    ).status_code == 404
    assert _evaluar(
        cliente_bd,
        b,
        evaluacion["id"],
        str(datos["estudiante"]),
        [{"criterio_id": "x", "puntaje": 1}],
    ).status_code == 404


def test_permisos_de_evaluacion(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, taller = str(datos["est"]), str(datos["taller"])
    checklist = datos["checklist"]
    assert isinstance(checklist, dict)
    docente = _usuario_con_rol(
        cliente_bd, est, "docente.eval@liceo.cl", "DOCENTE"
    )
    utp = _usuario_con_rol(cliente_bd, est, "utp.eval@liceo.cl", "UTP")
    psicosocial = _usuario_con_rol(
        cliente_bd, est, "psico.eval@liceo.cl", "PSICOSOCIAL"
    )

    creada = _crear_evaluacion(
        cliente_bd, est, taller, str(checklist["version_id"]), headers=docente
    )
    assert creada.status_code == 201, creada.text

    evaluada = _evaluar(
        cliente_bd,
        est,
        creada.json()["id"],
        str(datos["estudiante"]),
        [
            {"criterio_id": checklist["criterios"][0]["id"], "puntaje": 4},
            {"criterio_id": checklist["criterios"][1]["id"], "puntaje": 4},
        ],
        headers=docente,
    )
    assert evaluada.status_code == 201, evaluada.text

    assert cliente_bd.get(
        f"{BASE}/{est}/evaluaciones/{creada.json()['id']}", headers=utp
    ).status_code == 200
    assert _evaluar(
        cliente_bd,
        est,
        creada.json()["id"],
        str(datos["segundo"]),
        [
            {"criterio_id": checklist["criterios"][0]["id"], "puntaje": 1},
            {"criterio_id": checklist["criterios"][1]["id"], "puntaje": 1},
        ],
        headers=utp,
    ).status_code == 403
    assert cliente_bd.get(
        f"{BASE}/{est}/evaluaciones/{creada.json()['id']}", headers=psicosocial
    ).status_code == 403


def test_asistencia_taller_con_qr_y_evidencia(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, taller = str(datos["est"]), str(datos["taller"])

    acceso = cliente_bd.post(
        f"{BASE}/{est}/talleres/{taller}/acceso", json={"minutos_vigencia": 45}
    )
    assert acceso.status_code == 201, acceso.text
    cuerpo = acceso.json()
    assert cuerpo["token"]

    actividad = cliente_bd.get(f"/api/publico/{cuerpo['token']}")
    assert actividad.status_code == 200
    assert actividad.json()["tipo"] == "SALIDA"
    assert "Asistencia" in actividad.json()["titulo"]

    firma = cliente_bd.post(
        f"/api/publico/{cuerpo['token']}/registros",
        json={"run": _rut(20_100_001), "nombre": "Ana Pérez"},
    )
    assert firma.status_code == 201, firma.text
    evidencia = firma.json()["evidencia"]
    assert cliente_bd.get(
        f"/api/publico/evidencias/{evidencia['id']}"
    ).json()["integra"] is True

    segundo = cliente_bd.post(
        f"{BASE}/{est}/talleres/{taller}/acceso", json={}
    )
    assert segundo.status_code == 409
    assert "ya tiene un enlace" in segundo.json()["detail"]

    listado = cliente_bd.get(
        f"{BASE}/{est}/talleres", params={"anio_escolar_id": datos["anio"]}
    ).json()
    assert listado[0]["sesion_publica_id"] == cuerpo["sesion_publica_id"]

    bloqueado = cliente_bd.delete(f"{BASE}/{est}/talleres/{taller}")
    assert bloqueado.status_code == 409
    assert "asistencias" in bloqueado.json()["detail"]
