"""Pruebas del motor de reglas y alertas automáticas (T5.1)."""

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


def _regla(
    cliente: TestClient,
    est: str,
    anio: str,
    nombre: str,
    tipo: str,
    operador: str,
    umbral: float,
    destinatario: str,
    *,
    activa: bool = True,
    headers: dict[str, str] | None = None,
) -> dict:
    respuesta = cliente.post(
        f"{BASE}/{est}/reglas-alerta",
        json={
            "anio_escolar_id": anio,
            "nombre": nombre,
            "tipo": tipo,
            "operador": operador,
            "umbral": umbral,
            "destinatario": destinatario,
            "activa": activa,
        },
        headers=headers,
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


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


def _importar_academico(
    cliente: TestClient, est: str, anio: str, run1: str, run2: str
) -> None:
    filas = [
        ["RUN", "Periodo", "Ramo", "Nota", "Asistencia"],
        [run1, "Semestre 1", "Matemática", "4,0", "90"],
        [run1, "Semestre 1", "Lenguaje", "5,0", "90"],
        [run1, "Semestre 2", "Matemática", "3,5", "80"],
        [run2, "Semestre 1", "Matemática", "6,0", "95"],
        [run2, "Semestre 2", "Matemática", "", "80"],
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
            "nombre": "Taller motor alertas",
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
    for estudiante, puntaje in ((primero, 4), (segundo, 6)):
        respuesta = cliente.post(
            f"{BASE}/{est}/evaluaciones/{evaluacion}/estudiantes",
            json={
                "estudiante_id": estudiante,
                "resultados": [{"criterio_id": criterio, "puntaje": puntaje}],
            },
        )
        assert respuesta.status_code == 201, respuesta.text


def _preparar(cliente: TestClient, nombre: str = "Liceo Motor") -> dict[str, object]:
    est = cliente.post("/api/establecimientos", json={"nombre": nombre}).json()["id"]
    anio = cliente.post(f"{BASE}/{est}/anios", json={"nombre": "2026"}).json()["id"]
    assert cliente.post(f"{BASE}/{est}/anios/{anio}/activar").status_code == 200
    curso = cliente.post(
        f"{BASE}/{est}/cursos",
        json={"anio_escolar_id": anio, "nombre": "5° Básico A"},
    ).json()["id"]
    run1, run2 = _rut(20_500_001), _rut(20_500_002)
    primero = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": run1,
            "nombres": "Ana",
            "apellidos": "Pérez",
        },
    ).json()["id"]
    segundo = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": run2,
            "nombres": "Bruno",
            "apellidos": "Soto",
        },
    ).json()["id"]

    _importar_academico(cliente, est, anio, run1, run2)
    _crear_dia(cliente, est, anio, primero, "INICIAL", global_=50)
    _crear_dia(cliente, est, anio, primero, "INTERMEDIO", global_=70)
    _crear_dia(
        cliente,
        est,
        anio,
        primero,
        "FINAL",
        indicadores=[{"nombre": "Lectura", "puntaje": 80}],
    )
    _crear_dia(cliente, est, anio, segundo, "INICIAL", global_=60)
    _crear_dia(cliente, est, anio, segundo, "FINAL", global_=55)
    _evaluar_habilidades(cliente, est, anio, primero, segundo)

    _regla(
        cliente,
        est,
        anio,
        "Notas bajas",
        "BRECHA_ACADEMICA",
        "MENOR_O_IGUAL",
        4.5,
        "UTP",
    )
    _regla(
        cliente,
        est,
        anio,
        "DIA bajo",
        "BRECHA_DIA",
        "MENOR_QUE",
        60,
        "DIRECTOR",
    )
    _regla(
        cliente,
        est,
        anio,
        "Talleres bajos",
        "HABILIDAD",
        "MENOR_O_IGUAL",
        55,
        "DOCENTE",
    )
    _regla(
        cliente,
        est,
        anio,
        "Convivencia",
        "CONVIVENCIA",
        "MAYOR_QUE",
        2,
        "PSICOSOCIAL",
    )
    _regla(
        cliente,
        est,
        anio,
        "Inactiva",
        "BRECHA_DIA",
        "MENOR_O_IGUAL",
        100,
        "UTP",
        activa=False,
    )
    return {
        "est": est,
        "anio": anio,
        "curso": curso,
        "primero": primero,
        "segundo": segundo,
        "run1": run1,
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


def test_generar_alertas_por_regla_sin_duplicar_y_auditar(
    cliente_bd: TestClient,
) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]

    primera = cliente_bd.post(
        f"{BASE}/{est}/alertas/generar", json={"anio_escolar_id": anio}
    )
    assert primera.status_code == 200, primera.text
    assert primera.json() == {
        "reglas_evaluadas": 4,
        "alertas_creadas": 5,
        "alertas_omitidas": 0,
    }

    segunda = cliente_bd.post(
        f"{BASE}/{est}/alertas/generar", json={"anio_escolar_id": anio}
    )
    assert segunda.status_code == 200, segunda.text
    assert segunda.json() == {
        "reglas_evaluadas": 4,
        "alertas_creadas": 0,
        "alertas_omitidas": 5,
    }

    listado = cliente_bd.get(
        f"{BASE}/{est}/alertas", params={"anio_escolar_id": anio}
    )
    assert listado.status_code == 200, listado.text
    alertas = listado.json()
    assert len(alertas) == 5
    mensajes = {fila["mensaje"] for fila in alertas}
    assert mensajes == {
        "Brecha académica: 4.5 en Semestre 1 (regla menor o igual que 4.5).",
        "Brecha académica: 3.5 en Semestre 2 (regla menor o igual que 4.5).",
        "Brecha en hito DIA: 50 en INICIAL (regla menor que 60).",
        "Brecha en hito DIA: 55 en FINAL (regla menor que 60).",
        "Logro en talleres: 40 en Anual (regla menor o igual que 55).",
    }
    assert all(fila["estado"] == "ABIERTA" for fila in alertas)
    assert all(fila["sugerencia"] for fila in alertas)
    assert all(fila["curso"] == "5° Básico A" for fila in alertas)
    assert {fila["run"] for fila in alertas} == {datos["run1"], _rut(20_500_002)}

    por_tipo = cliente_bd.get(
        f"{BASE}/{est}/alertas",
        params={"anio_escolar_id": anio, "tipo": "BRECHA_DIA"},
    ).json()
    assert len(por_tipo) == 2
    assert {fila["destinatario"] for fila in por_tipo} == {"DIRECTOR"}
    docentes = cliente_bd.get(
        f"{BASE}/{est}/alertas",
        params={"anio_escolar_id": anio, "destinatario": "DOCENTE"},
    ).json()
    assert len(docentes) == 1
    assert docentes[0]["valor"] == 40.0
    assert docentes[0]["umbral"] == 55.0
    assert docentes[0]["regla_nombre"] == "Talleres bajos"
    por_curso = cliente_bd.get(
        f"{BASE}/{est}/alertas",
        params={"anio_escolar_id": anio, "curso_id": datos["curso"]},
    ).json()
    assert len(por_curso) == 5
    assert (
        cliente_bd.get(
            f"{BASE}/{est}/alertas",
            params={"anio_escolar_id": anio, "curso_id": "no-existe"},
        ).json()
        == []
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{est}/alertas",
            params={"anio_escolar_id": anio, "tipo": "OTRA"},
        ).status_code
        == 422
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{est}/alertas", params={"anio_escolar_id": "no-existe"}
        ).status_code
        == 404
    )

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": est}
        ).json()
    }
    assert "alertas.generadas" in acciones

    resultados = cliente_bd.get(
        f"{BASE}/{est}/resultados-dia",
        params={"anio_escolar_id": anio, "estudiante_id": datos["primero"]},
    ).json()
    for resultado in resultados:
        assert (
            cliente_bd.delete(
                f"{BASE}/{est}/resultados-dia/{resultado['id']}"
            ).status_code
            == 204
        )
    bloqueado = cliente_bd.delete(f"{BASE}/{est}/estudiantes/{datos['primero']}")
    assert bloqueado.status_code == 409
    assert "alertas generadas" in bloqueado.json()["detail"]


def test_actualizar_estado_y_anio_cerrado(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    assert (
        cliente_bd.post(
            f"{BASE}/{est}/alertas/generar", json={"anio_escolar_id": anio}
        ).status_code
        == 200
    )
    alertas = cliente_bd.get(
        f"{BASE}/{est}/alertas", params={"anio_escolar_id": anio}
    ).json()
    alerta = alertas[0]
    ruta = f"{BASE}/{est}/alertas/{alerta['id']}"

    resuelta = cliente_bd.patch(ruta, json={"estado": "RESUELTA"})
    assert resuelta.status_code == 200, resuelta.text
    assert resuelta.json()["estado"] == "RESUELTA"
    assert resuelta.json()["id"] == alerta["id"]
    assert (
        len(
            cliente_bd.get(
                f"{BASE}/{est}/alertas",
                params={"anio_escolar_id": anio, "estado": "RESUELTA"},
            ).json()
        )
        == 1
    )
    assert (
        len(
            cliente_bd.get(
                f"{BASE}/{est}/alertas",
                params={"anio_escolar_id": anio, "estado": "ABIERTA"},
            ).json()
        )
        == 4
    )
    assert (
        cliente_bd.patch(ruta, json={"estado": "INVALIDA"}).status_code == 422
    )
    assert (
        cliente_bd.patch(
            f"{BASE}/{est}/alertas/no-existe", json={"estado": "RESUELTA"}
        ).status_code
        == 404
    )

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": est}
        ).json()
    }
    assert "alerta.estado_actualizado" in acciones

    assert cliente_bd.post(f"{BASE}/{est}/anios/{anio}/cerrar").status_code == 200
    assert (
        cliente_bd.get(
            f"{BASE}/{est}/alertas", params={"anio_escolar_id": anio}
        ).status_code
        == 200
    )
    assert (
        cliente_bd.post(
            f"{BASE}/{est}/alertas/generar", json={"anio_escolar_id": anio}
        ).status_code
        == 409
    )
    assert (
        cliente_bd.patch(ruta, json={"estado": "DESCARTADA"}).status_code == 409
    )


def test_permisos_y_aislamiento_en_alertas(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd, "Liceo A")
    est, anio = datos["est"], datos["anio"]
    utp = _usuario_con_rol(cliente_bd, est, "utp.motor@liceo.cl", "UTP")
    director = _usuario_con_rol(
        cliente_bd, est, "director.motor@liceo.cl", "DIRECTOR"
    )
    docente = _usuario_con_rol(
        cliente_bd, est, "docente.motor@liceo.cl", "DOCENTE"
    )
    psicosocial = _usuario_con_rol(
        cliente_bd, est, "psico.motor@liceo.cl", "PSICOSOCIAL"
    )

    generada = cliente_bd.post(
        f"{BASE}/{est}/alertas/generar",
        json={"anio_escolar_id": anio},
        headers=utp,
    )
    assert generada.status_code == 200, generada.text
    assert generada.json()["alertas_creadas"] == 5

    for cabecera in (director, docente, psicosocial, utp):
        assert (
            cliente_bd.get(
                f"{BASE}/{est}/alertas",
                params={"anio_escolar_id": anio},
                headers=cabecera,
            ).status_code
            == 200
        )

    for cabecera in (director, docente, psicosocial):
        assert (
            cliente_bd.post(
                f"{BASE}/{est}/alertas/generar",
                json={"anio_escolar_id": anio},
                headers=cabecera,
            ).status_code
            == 403
        )
        assert (
            cliente_bd.patch(
                f"{BASE}/{est}/alertas/no-existe",
                json={"estado": "RESUELTA"},
                headers=cabecera,
            ).status_code
            == 403
        )

    otro = _preparar(cliente_bd, "Liceo B")
    est_b = otro["est"]
    assert (
        cliente_bd.get(
            f"{BASE}/{est_b}/alertas", params={"anio_escolar_id": anio}
        ).status_code
        == 404
    )
    assert (
        cliente_bd.post(
            f"{BASE}/{est_b}/alertas/generar",
            json={"anio_escolar_id": anio},
        ).status_code
        == 404
    )
    assert (
        cliente_bd.patch(
            f"{BASE}/{est_b}/alertas/no-existe", json={"estado": "RESUELTA"}
        ).status_code
        == 404
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{est_b}/alertas",
            params={"anio_escolar_id": anio},
            headers=utp,
        ).status_code
        == 403
    )
