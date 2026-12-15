"""Pruebas de los 3 hitos anuales DIA (T4.2)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd
from fastapi.testclient import TestClient

from prismapme.domain.nucleo.rut import calcular_dv

BASE = "/api/establecimientos"


def _rut(numero: int) -> str:
    cuerpo = f"{numero:08d}"
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _preparar(cliente: TestClient, nombre: str = "Liceo DIA") -> dict[str, str]:
    est = cliente.post("/api/establecimientos", json={"nombre": nombre}).json()["id"]
    anio = cliente.post(f"{BASE}/{est}/anios", json={"nombre": "2026"}).json()["id"]
    assert cliente.post(f"{BASE}/{est}/anios/{anio}/activar").status_code == 200
    curso = cliente.post(
        f"{BASE}/{est}/cursos",
        json={"anio_escolar_id": anio, "nombre": "5° Básico A"},
    ).json()["id"]
    otro_curso = cliente.post(
        f"{BASE}/{est}/cursos",
        json={"anio_escolar_id": anio, "nombre": "8° Básico B"},
    ).json()["id"]
    primero = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": _rut(20_300_001),
            "nombres": "Ana",
            "apellidos": "Pérez",
        },
    ).json()["id"]
    segundo = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": _rut(20_300_002),
            "nombres": "Bruno",
            "apellidos": "Soto",
        },
    ).json()["id"]
    tercero = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": otro_curso,
            "run": _rut(20_300_003),
            "nombres": "Carla",
            "apellidos": "Rojas",
        },
    ).json()["id"]
    return {
        "est": est,
        "anio": anio,
        "curso": curso,
        "otro_curso": otro_curso,
        "primero": primero,
        "segundo": segundo,
        "tercero": tercero,
    }


def _crear(
    cliente: TestClient,
    est: str,
    anio: str,
    estudiante: str,
    hito: str,
    *,
    puntaje_global: float | None = None,
    indicadores: list[dict] | None = None,
    headers: dict[str, str] | None = None,
):
    cuerpo: dict[str, object] = {
        "anio_escolar_id": anio,
        "estudiante_id": estudiante,
        "hito": hito,
    }
    if puntaje_global is not None:
        cuerpo["puntaje_global"] = puntaje_global
    if indicadores is not None:
        cuerpo["indicadores"] = indicadores
    return cliente.post(
        f"{BASE}/{est}/resultados-dia", json=cuerpo, headers=headers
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


def test_registrar_resultado_con_global_e_indicadores_y_duplicado(
    cliente_bd: TestClient,
) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]

    creado = _crear(
        cliente_bd,
        est,
        anio,
        datos["primero"],
        "INICIAL",
        puntaje_global=72.5,
        indicadores=[
            {"nombre": "Lectura", "puntaje": 80},
            {"nombre": "  Matemática ", "puntaje": 65.444},
        ],
    )
    assert creado.status_code == 201, creado.text
    cuerpo = creado.json()
    assert cuerpo["hito"] == "INICIAL"
    assert cuerpo["puntaje_global"] == 72.5
    assert cuerpo["run"] == _rut(20_300_001)
    assert cuerpo["nombres"] == "Ana"
    assert cuerpo["curso"] == "5° Básico A"
    assert [item["nombre"] for item in cuerpo["indicadores"]] == [
        "Lectura",
        "Matemática",
    ]
    assert cuerpo["indicadores"][1]["puntaje"] == 65.44

    repetido = _crear(
        cliente_bd, est, anio, datos["primero"], "INICIAL", puntaje_global=90
    )
    assert repetido.status_code == 409
    assert "ya tiene un resultado DIA" in repetido.json()["detail"]

    otro_hito = _crear(
        cliente_bd,
        est,
        anio,
        datos["primero"],
        "INTERMEDIO",
        indicadores=[{"nombre": "Lectura", "puntaje": 85}],
    )
    assert otro_hito.status_code == 201, otro_hito.text
    assert otro_hito.json()["puntaje_global"] is None
    assert otro_hito.json()["indicadores"][0]["puntaje"] == 85.0

    solo_global = _crear(
        cliente_bd, est, anio, datos["primero"], "FINAL", puntaje_global=91
    )
    assert solo_global.status_code == 201, solo_global.text
    assert solo_global.json()["indicadores"] == []

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": est}
        ).json()
    }
    assert "resultado_dia.creado" in acciones


def test_validaciones_de_resultado_dia(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]

    sin_contenido = _crear(cliente_bd, est, anio, datos["primero"], "INICIAL")
    assert sin_contenido.status_code == 422
    assert "puntaje global o al menos un indicador" in sin_contenido.json()["detail"]

    fuera_de_rango = _crear(
        cliente_bd, est, anio, datos["primero"], "INICIAL", puntaje_global=101
    )
    assert fuera_de_rango.status_code == 422

    indicador_raro = _crear(
        cliente_bd,
        est,
        anio,
        datos["primero"],
        "INICIAL",
        puntaje_global=50,
        indicadores=[
            {"nombre": "Lectura", "puntaje": 70},
            {"nombre": "lectura", "puntaje": 60},
        ],
    )
    assert indicador_raro.status_code == 422
    assert "repetido" in indicador_raro.json()["detail"]

    nombre_vacio = _crear(
        cliente_bd,
        est,
        anio,
        datos["primero"],
        "INICIAL",
        indicadores=[{"nombre": "   ", "puntaje": 10}],
    )
    assert nombre_vacio.status_code == 422

    otro_anio = cliente_bd.post(
        f"{BASE}/{est}/anios", json={"nombre": "2027"}
    ).json()["id"]
    estudiante_otro_anio = cliente_bd.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": otro_anio,
            "curso_id": cliente_bd.post(
                f"{BASE}/{est}/cursos",
                json={"anio_escolar_id": otro_anio, "nombre": "1° Medio"},
            ).json()["id"],
            "run": _rut(20_399_999),
            "nombres": "Diego",
            "apellidos": "Muñoz",
        },
    ).json()["id"]
    estudiante_ajeno = _crear(
        cliente_bd, est, anio, estudiante_otro_anio, "INICIAL", puntaje_global=50
    )
    assert estudiante_ajeno.status_code == 404

    anio_ajeno = _crear(
        cliente_bd, est, "no-existe", datos["primero"], "INICIAL", puntaje_global=50
    )
    assert anio_ajeno.status_code == 404

    hito_invalido = _crear(
        cliente_bd, est, anio, datos["primero"], "JUNIO", puntaje_global=50
    )
    assert hito_invalido.status_code == 422

    assert (
        cliente_bd.get(
            f"{BASE}/{est}/resultados-dia", params={"anio_escolar_id": anio}
        ).json()
        == []
    )


def test_actualizar_y_eliminar_resultado_dia(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    creado = _crear(
        cliente_bd,
        est,
        anio,
        datos["primero"],
        "INICIAL",
        puntaje_global=70,
        indicadores=[{"nombre": "Lectura", "puntaje": 80}],
    ).json()
    ruta = f"{BASE}/{est}/resultados-dia/{creado['id']}"

    detalle = cliente_bd.get(ruta)
    assert detalle.status_code == 200
    assert detalle.json()["indicadores"][0]["nombre"] == "Lectura"

    solo_global = cliente_bd.patch(ruta, json={"puntaje_global": 75})
    assert solo_global.status_code == 200, solo_global.text
    assert solo_global.json()["puntaje_global"] == 75.0
    assert solo_global.json()["indicadores"][0]["puntaje"] == 80.0

    reemplazo = cliente_bd.patch(
        ruta,
        json={
            "puntaje_global": None,
            "indicadores": [{"nombre": "Matemática", "puntaje": 66.667}],
        },
    )
    assert reemplazo.status_code == 200, reemplazo.text
    cuerpo = reemplazo.json()
    assert cuerpo["puntaje_global"] is None
    assert [(i["nombre"], i["puntaje"]) for i in cuerpo["indicadores"]] == [
        ("Matemática", 66.67)
    ]

    vacio = cliente_bd.patch(ruta, json={"indicadores": []})
    assert vacio.status_code == 422
    assert "puntaje global o al menos un indicador" in vacio.json()["detail"]

    sin_cambios = cliente_bd.patch(ruta, json={})
    assert sin_cambios.status_code == 200
    assert sin_cambios.json()["indicadores"][0]["puntaje"] == 66.67

    assert cliente_bd.delete(ruta).status_code == 204
    assert cliente_bd.get(ruta).status_code == 404
    assert cliente_bd.delete(ruta).status_code == 404

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": est}
        ).json()
    }
    assert {"resultado_dia.actualizado", "resultado_dia.eliminado"} <= acciones


def test_listar_filtros_resumen_y_eliminar_estudiante(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    assert (
        _crear(
            cliente_bd, est, anio, datos["primero"], "INICIAL", puntaje_global=80
        ).status_code
        == 201
    )
    assert (
        _crear(
            cliente_bd, est, anio, datos["segundo"], "INICIAL", puntaje_global=60
        ).status_code
        == 201
    )
    assert (
        _crear(
            cliente_bd, est, anio, datos["segundo"], "FINAL", puntaje_global=90
        ).status_code
        == 201
    )
    assert (
        _crear(
            cliente_bd,
            est,
            anio,
            datos["primero"],
            "FINAL",
            indicadores=[{"nombre": "Lectura", "puntaje": 77}],
        ).status_code
        == 201
    )

    todos = cliente_bd.get(
        f"{BASE}/{est}/resultados-dia", params={"anio_escolar_id": anio}
    ).json()
    assert len(todos) == 4

    inicial = cliente_bd.get(
        f"{BASE}/{est}/resultados-dia",
        params={"anio_escolar_id": anio, "hito": "INICIAL"},
    ).json()
    assert len(inicial) == 2
    assert [fila["apellidos"] for fila in inicial] == ["Pérez", "Soto"]

    por_curso = cliente_bd.get(
        f"{BASE}/{est}/resultados-dia",
        params={"anio_escolar_id": anio, "curso_id": datos["otro_curso"]},
    ).json()
    assert por_curso == []

    por_estudiante = cliente_bd.get(
        f"{BASE}/{est}/resultados-dia",
        params={"anio_escolar_id": anio, "estudiante_id": datos["segundo"]},
    ).json()
    assert len(por_estudiante) == 2

    hito_invalido = cliente_bd.get(
        f"{BASE}/{est}/resultados-dia",
        params={"anio_escolar_id": anio, "hito": "JUNIO"},
    )
    assert hito_invalido.status_code == 422

    resumen = cliente_bd.get(
        f"{BASE}/{est}/resultados-dia/resumen",
        params={"anio_escolar_id": anio, "hito": "INICIAL"},
    )
    assert resumen.status_code == 200, resumen.text
    cursos = {fila["curso"]: fila for fila in resumen.json()}
    assert cursos["5° Básico A"] == {
        "curso_id": datos["curso"],
        "curso": "5° Básico A",
        "total_estudiantes": 2,
        "con_resultado": 2,
        "promedio_global": 70.0,
    }
    assert cursos["8° Básico B"] == {
        "curso_id": datos["otro_curso"],
        "curso": "8° Básico B",
        "total_estudiantes": 1,
        "con_resultado": 0,
        "promedio_global": None,
    }

    resumen_final = cliente_bd.get(
        f"{BASE}/{est}/resultados-dia/resumen",
        params={"anio_escolar_id": anio, "hito": "FINAL"},
    ).json()
    curso_a = next(fila for fila in resumen_final if fila["curso"] == "5° Básico A")
    assert curso_a["con_resultado"] == 2
    assert curso_a["promedio_global"] == 90.0

    bloqueado = cliente_bd.delete(f"{BASE}/{est}/estudiantes/{datos['primero']}")
    assert bloqueado.status_code == 409
    assert "resultados DIA" in bloqueado.json()["detail"]


def test_anio_cerrado_bloquea_escritura_pero_no_lectura(
    cliente_bd: TestClient,
) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    creado = _crear(
        cliente_bd, est, anio, datos["primero"], "INICIAL", puntaje_global=70
    ).json()
    ruta = f"{BASE}/{est}/resultados-dia/{creado['id']}"
    assert cliente_bd.post(f"{BASE}/{est}/anios/{anio}/cerrar").status_code == 200

    assert (
        cliente_bd.get(
            f"{BASE}/{est}/resultados-dia", params={"anio_escolar_id": anio}
        ).status_code
        == 200
    )
    assert cliente_bd.get(ruta).status_code == 200
    assert (
        cliente_bd.get(
            f"{BASE}/{est}/resultados-dia/resumen",
            params={"anio_escolar_id": anio, "hito": "INICIAL"},
        ).status_code
        == 200
    )

    assert (
        _crear(
            cliente_bd, est, anio, datos["segundo"], "INICIAL", puntaje_global=60
        ).status_code
        == 409
    )
    assert cliente_bd.patch(ruta, json={"puntaje_global": 80}).status_code == 409
    assert cliente_bd.delete(ruta).status_code == 409


def test_permisos_y_aislamiento_entre_establecimientos(
    cliente_bd: TestClient,
) -> None:
    datos = _preparar(cliente_bd, "Liceo A")
    est, anio = datos["est"], datos["anio"]
    otro = _preparar(cliente_bd, "Liceo B")
    utp = _usuario_con_rol(cliente_bd, est, "utp.dia@liceo.cl", "UTP")
    docente = _usuario_con_rol(cliente_bd, est, "docente.dia@liceo.cl", "DOCENTE")
    psicosocial = _usuario_con_rol(cliente_bd, est, "psico.dia@liceo.cl", "PSICOSOCIAL")

    creado = _crear(
        cliente_bd,
        est,
        anio,
        datos["primero"],
        "INTERMEDIO",
        puntaje_global=68,
        headers=utp,
    )
    assert creado.status_code == 201, creado.text
    resultado_id = creado.json()["id"]
    ruta = f"{BASE}/{est}/resultados-dia/{resultado_id}"

    assert (
        cliente_bd.get(
            f"{BASE}/{est}/resultados-dia",
            params={"anio_escolar_id": anio},
            headers=docente,
        ).status_code
        == 200
    )
    assert cliente_bd.get(ruta, headers=docente).status_code == 200
    assert (
        _crear(
            cliente_bd,
            est,
            anio,
            datos["segundo"],
            "INICIAL",
            puntaje_global=50,
            headers=docente,
        ).status_code
        == 403
    )
    assert (
        cliente_bd.patch(ruta, json={"puntaje_global": 90}, headers=docente).status_code
        == 403
    )
    assert cliente_bd.delete(ruta, headers=docente).status_code == 403

    assert (
        cliente_bd.get(
            f"{BASE}/{est}/resultados-dia",
            params={"anio_escolar_id": anio},
            headers=psicosocial,
        ).status_code
        == 403
    )
    assert (
        _crear(
            cliente_bd,
            est,
            anio,
            datos["segundo"],
            "INICIAL",
            puntaje_global=50,
            headers=psicosocial,
        ).status_code
        == 403
    )

    est_b = otro["est"]
    assert (
        cliente_bd.get(
            f"{BASE}/{est_b}/resultados-dia", params={"anio_escolar_id": anio}
        ).status_code
        == 404
    )
    assert (
        cliente_bd.get(f"{BASE}/{est_b}/resultados-dia/{resultado_id}").status_code
        == 404
    )
    assert (
        cliente_bd.patch(
            f"{BASE}/{est_b}/resultados-dia/{resultado_id}",
            json={"puntaje_global": 10},
        ).status_code
        == 404
    )
    assert (
        cliente_bd.delete(f"{BASE}/{est_b}/resultados-dia/{resultado_id}").status_code
        == 404
    )
    assert (
        _crear(
            cliente_bd,
            est_b,
            otro["anio"],
            otro["primero"],
            "INICIAL",
            puntaje_global=50,
            headers=utp,
        ).status_code
        == 403
    )
