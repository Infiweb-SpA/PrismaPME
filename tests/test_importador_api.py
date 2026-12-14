"""Pruebas del importador CSV/XLSX de Appoderado (T4.1)."""

from __future__ import annotations

import io
import json

from conftest import cabecera_de, crear_usuario_en_bd
from fastapi.testclient import TestClient
from openpyxl import Workbook

from prismapme.domain.nucleo.rut import calcular_dv

BASE = "/api/establecimientos"


def _rut(numero: int) -> str:
    cuerpo = f"{numero:08d}"
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _preparar(cliente: TestClient, nombre: str = "Liceo Ingesta") -> dict[str, str]:
    est = cliente.post("/api/establecimientos", json={"nombre": nombre}).json()["id"]
    anio = cliente.post(f"{BASE}/{est}/anios", json={"nombre": "2026"}).json()["id"]
    assert cliente.post(f"{BASE}/{est}/anios/{anio}/activar").status_code == 200
    curso = cliente.post(
        f"{BASE}/{est}/cursos", json={"anio_escolar_id": anio, "nombre": "1° Medio A"}
    ).json()["id"]
    primero = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": _rut(20_200_001),
            "nombres": "Ana",
            "apellidos": "Pérez",
        },
    ).json()["id"]
    segundo = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": _rut(20_200_002),
            "nombres": "Bruno",
            "apellidos": "Soto",
        },
    ).json()["id"]
    return {
        "est": est,
        "anio": anio,
        "curso": curso,
        "primero": primero,
        "segundo": segundo,
        "run1": _rut(20_200_001),
        "run2": _rut(20_200_002),
    }


def _csv(filas: list[list[str]], delimitador: str = ";") -> bytes:
    return ("\n".join(delimitador.join(fila) for fila in filas) + "\n").encode("utf-8")


def _xlsx(filas: list[list[object]]) -> bytes:
    libro = Workbook()
    hoja = libro.active
    for fila in filas:
        hoja.append(fila)
    buffer = io.BytesIO()
    libro.save(buffer)
    libro.close()
    return buffer.getvalue()


def _subir(
    cliente: TestClient,
    ruta: str,
    contenido: bytes,
    nombre: str = "notas.csv",
    *,
    datos: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
):
    return cliente.post(
        ruta,
        files={"archivo": (nombre, contenido, "application/octet-stream")},
        data=datos or {},
        headers=headers,
    )


def _mapeo(mapeo: dict[str, str]) -> str:
    return json.dumps(mapeo)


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


def test_detectar_columnas_csv_y_xlsx(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est = datos["est"]

    csv = _csv([["RUN", "Ramo", "Nota"], [datos["run1"], "Matemática", "6,5"]])
    columnas_csv = _subir(
        cliente_bd, f"{BASE}/{est}/importaciones/columnas", csv, "notas.csv"
    )
    assert columnas_csv.status_code == 200, columnas_csv.text
    assert columnas_csv.json()["columnas"] == ["RUN", "Ramo", "Nota"]

    xlsx = _xlsx([["RUN", "Ramo", "Nota"], [datos["run1"], "Lenguaje", 6.0]])
    columnas_xlsx = _subir(
        cliente_bd, f"{BASE}/{est}/importaciones/columnas", xlsx, "notas.xlsx"
    )
    assert columnas_xlsx.status_code == 200, columnas_xlsx.text
    assert columnas_xlsx.json()["columnas"] == ["RUN", "Ramo", "Nota"]

    no_soportado = _subir(
        cliente_bd, f"{BASE}/{est}/importaciones/columnas", b"hola", "notas.txt"
    )
    assert no_soportado.status_code == 422


def test_plantillas_importacion_crud(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est = datos["est"]
    mapeo = {"run": "RUN", "asignatura": "Ramo", "nota": "Nota"}

    creada = cliente_bd.post(
        f"{BASE}/{est}/plantillas-importacion",
        json={"nombre": "Notas semestrales", "descripcion": "Formato 2026", "mapeo": mapeo},
    )
    assert creada.status_code == 201, creada.text
    plantilla = creada.json()
    assert plantilla["mapeo"] == mapeo

    repetida = cliente_bd.post(
        f"{BASE}/{est}/plantillas-importacion",
        json={"nombre": "Notas semestrales", "mapeo": mapeo},
    )
    sin_run = cliente_bd.post(
        f"{BASE}/{est}/plantillas-importacion",
        json={"nombre": "Sin run", "mapeo": {"nota": "Nota"}},
    )
    campo_raro = cliente_bd.post(
        f"{BASE}/{est}/plantillas-importacion",
        json={"nombre": "Raro", "mapeo": {"run": "RUN", "otro": "X"}},
    )
    assert repetida.status_code == 409
    assert sin_run.status_code == 422
    assert campo_raro.status_code == 422

    listado = cliente_bd.get(f"{BASE}/{est}/plantillas-importacion")
    assert [fila["id"] for fila in listado.json()] == [plantilla["id"]]

    actualizada = cliente_bd.patch(
        f"{BASE}/{est}/plantillas-importacion/{plantilla['id']}",
        json={"descripcion": "Actualizada", "mapeo": {**mapeo, "asistencia": "Asistencia"}},
    )
    assert actualizada.status_code == 200
    assert actualizada.json()["descripcion"] == "Actualizada"

    assert (
        cliente_bd.delete(
            f"{BASE}/{est}/plantillas-importacion/{plantilla['id']}"
        ).status_code
        == 204
    )

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": est}
        ).json()
    }
    assert {"plantilla_importacion.creada", "plantilla_importacion.eliminada"} <= acciones


def test_previsualizar_csv_valido_e_invalido(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    mapeo = {
        "run": "RUN",
        "periodo": "Periodo",
        "asignatura": "Ramo",
        "nota": "Nota",
        "asistencia": "Asistencia",
        "anotacion": "Anotación",
    }
    csv = _csv(
        [
            ["RUN", "Periodo", "Ramo", "Nota", "Asistencia", "Anotación"],
            [datos["run1"], "Semestre 1", "Matemática", "6,5", "95%", ""],
            [datos["run2"], "Semestre 1", "", "", "90", "Participa bien"],
            ["12.345.678-9", "Semestre 1", "Matemática", "5", "", ""],
            [_rut(20_299_999), "Semestre 1", "Matemática", "5", "", ""],
            [datos["run1"], "Semestre 1", "Lenguaje", "8", "", ""],
            [datos["run2"], "Semestre 1", "", "5", "", ""],
        ]
    )

    respuesta = _subir(
        cliente_bd,
        f"{BASE}/{est}/importaciones/previsualizar",
        csv,
        datos={"anio_escolar_id": anio, "mapeo": _mapeo(mapeo)},
    )

    assert respuesta.status_code == 200, respuesta.text
    cuerpo = respuesta.json()
    assert cuerpo["columnas"][0] == "RUN"
    assert cuerpo["total_filas"] == 6
    assert cuerpo["validas"] == 2
    assert cuerpo["invalidas"] == 4
    validas = [fila for fila in cuerpo["filas"] if fila["valida"]]
    assert validas[0]["nota"] == 6.5
    assert validas[0]["asistencia"] == 95.0
    assert validas[0]["estudiante"] == "Pérez, Ana"
    invalidas = [fila for fila in cuerpo["filas"] if not fila["valida"]]
    assert any("RUN no es válido" in " ".join(f["errores"]) for f in invalidas)
    assert any("No existe un estudiante" in " ".join(f["errores"]) for f in invalidas)
    assert any("entre 1.0 y 7.0" in " ".join(f["errores"]) for f in invalidas)
    assert any("requiere una asignatura" in " ".join(f["errores"]) for f in invalidas)

    # Previsualizar no guarda nada.
    assert (
        cliente_bd.get(
            f"{BASE}/{est}/ingestas", params={"anio_escolar_id": anio}
        ).json()
        == []
    )


def test_confirmar_importacion_guarda_registros(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    plantilla = cliente_bd.post(
        f"{BASE}/{est}/plantillas-importacion",
        json={
            "nombre": "Base",
            "mapeo": {"run": "RUN", "asignatura": "Ramo", "nota": "Nota"},
        },
    ).json()
    csv = _csv(
        [
            ["RUN", "Ramo", "Nota"],
            [datos["run1"], "Matemática", "6,5"],
            [datos["run2"], "Lenguaje", "5,0"],
        ]
    )
    mapeo = {"run": "RUN", "asignatura": "Ramo", "nota": "Nota"}

    respuesta = _subir(
        cliente_bd,
        f"{BASE}/{est}/importaciones",
        csv,
        "notas_semestre.csv",
        datos={
            "anio_escolar_id": anio,
            "mapeo": _mapeo(mapeo),
            "plantilla_id": plantilla["id"],
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    ingesta = respuesta.json()
    assert ingesta["nombre_archivo"] == "notas_semestre.csv"
    assert ingesta["total_filas"] == 2
    assert ingesta["registros_creados"] == 2
    assert ingesta["plantilla_id"] == plantilla["id"]

    registros = cliente_bd.get(
        f"{BASE}/{est}/registros-academicos", params={"anio_escolar_id": anio}
    ).json()
    assert len(registros) == 2
    assert registros[0]["estudiante_id"] == datos["primero"]
    assert registros[0]["nota"] == 6.5
    assert registros[0]["asignatura"] == "Matemática"
    assert registros[1]["nota"] == 5.0

    filtrado = cliente_bd.get(
        f"{BASE}/{est}/registros-academicos",
        params={"anio_escolar_id": anio, "estudiante_id": datos["segundo"]},
    ).json()
    assert len(filtrado) == 1
    assert filtrado[0]["asignatura"] == "Lenguaje"

    lista = cliente_bd.get(
        f"{BASE}/{est}/ingestas", params={"anio_escolar_id": anio}
    ).json()
    assert [fila["id"] for fila in lista] == [ingesta["id"]]

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": est}
        ).json()
    }
    assert "ingesta.creada" in acciones


def test_confirmar_rechaza_filas_invalidas_y_archivo_vacio(
    cliente_bd: TestClient,
) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    mapeo = {"run": "RUN", "asignatura": "Ramo", "nota": "Nota"}
    con_error = _csv(
        [
            ["RUN", "Ramo", "Nota"],
            [datos["run1"], "Matemática", "6,5"],
            [datos["run1"], "Lenguaje", "9"],
        ]
    )

    rechazada = _subir(
        cliente_bd,
        f"{BASE}/{est}/importaciones",
        con_error,
        datos={"anio_escolar_id": anio, "mapeo": _mapeo(mapeo)},
    )
    assert rechazada.status_code == 422
    assert "inválida" in rechazada.json()["detail"]

    solo_cabecera = _csv([["RUN", "Ramo", "Nota"]])
    sin_filas = _subir(
        cliente_bd,
        f"{BASE}/{est}/importaciones",
        solo_cabecera,
        datos={"anio_escolar_id": anio, "mapeo": _mapeo(mapeo)},
    )
    assert sin_filas.status_code == 422

    assert (
        cliente_bd.get(
            f"{BASE}/{est}/ingestas", params={"anio_escolar_id": anio}
        ).json()
        == []
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{est}/registros-academicos", params={"anio_escolar_id": anio}
        ).json()
        == []
    )


def test_xlsx_previsualizar_y_confirmar(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    xlsx = _xlsx(
        [
            ["RUN", "Ramo", "Nota"],
            [datos["run1"], "Ciencias", 6.25],
            [datos["run2"], "Historia", 5.5],
        ]
    )
    mapeo = {"run": "RUN", "asignatura": "Ramo", "nota": "Nota"}

    previa = _subir(
        cliente_bd,
        f"{BASE}/{est}/importaciones/previsualizar",
        xlsx,
        "notas.xlsx",
        datos={"anio_escolar_id": anio, "mapeo": _mapeo(mapeo)},
    )
    assert previa.status_code == 200, previa.text
    assert previa.json()["validas"] == 2

    confirmada = _subir(
        cliente_bd,
        f"{BASE}/{est}/importaciones",
        xlsx,
        "notas.xlsx",
        datos={"anio_escolar_id": anio, "mapeo": _mapeo(mapeo)},
    )
    assert confirmada.status_code == 201, confirmada.text
    assert confirmada.json()["registros_creados"] == 2


def test_mapeo_errores_y_columna_inexistente(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    csv = _csv([["RUN", "Nota"], [datos["run1"], "5"]])

    json_malo = _subir(
        cliente_bd,
        f"{BASE}/{est}/importaciones/previsualizar",
        csv,
        datos={"anio_escolar_id": anio, "mapeo": "no-json"},
    )
    columna_ausente = _subir(
        cliente_bd,
        f"{BASE}/{est}/importaciones/previsualizar",
        csv,
        datos={
            "anio_escolar_id": anio,
            "mapeo": _mapeo({"run": "RUN", "nota": "Promedio"}),
        },
    )
    sin_run = _subir(
        cliente_bd,
        f"{BASE}/{est}/importaciones/previsualizar",
        csv,
        datos={"anio_escolar_id": anio, "mapeo": _mapeo({"nota": "Nota"})},
    )

    assert json_malo.status_code == 422
    assert columna_ausente.status_code == 422
    assert "Promedio" in columna_ausente.json()["detail"]
    assert sin_run.status_code == 422


def test_anio_cerrado_bloquea_confirmar_pero_no_previsualizar(
    cliente_bd: TestClient,
) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    mapeo = {"run": "RUN", "nota": "Nota"}
    csv = _csv([["RUN", "Nota"], [datos["run1"], "6"]])
    assert cliente_bd.post(f"{BASE}/{est}/anios/{anio}/cerrar").status_code == 200

    previa = _subir(
        cliente_bd,
        f"{BASE}/{est}/importaciones/previsualizar",
        csv,
        datos={"anio_escolar_id": anio, "mapeo": _mapeo(mapeo)},
    )
    confirmar = _subir(
        cliente_bd,
        f"{BASE}/{est}/importaciones",
        csv,
        datos={"anio_escolar_id": anio, "mapeo": _mapeo(mapeo)},
    )

    assert previa.status_code == 200
    assert confirmar.status_code == 409


def test_permisos_del_importador(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    utp = _usuario_con_rol(cliente_bd, est, "utp.ingesta@liceo.cl", "UTP")
    docente = _usuario_con_rol(
        cliente_bd, est, "docente.ingesta@liceo.cl", "DOCENTE"
    )
    psicosocial = _usuario_con_rol(
        cliente_bd, est, "psico.ingesta@liceo.cl", "PSICOSOCIAL"
    )
    csv = _csv([["RUN", "Nota"], [datos["run1"], "6"]])
    datos_form = {"anio_escolar_id": anio, "mapeo": _mapeo({"run": "RUN", "nota": "Nota"})}

    creada = cliente_bd.post(
        f"{BASE}/{est}/plantillas-importacion",
        json={"nombre": "UTP", "mapeo": {"run": "RUN", "nota": "Nota"}},
        headers=utp,
    )
    assert creada.status_code == 201, creada.text
    assert _subir(
        cliente_bd,
        f"{BASE}/{est}/importaciones/previsualizar",
        csv,
        datos=datos_form,
        headers=utp,
    ).status_code == 200

    assert cliente_bd.get(
        f"{BASE}/{est}/plantillas-importacion", headers=docente
    ).status_code == 200
    assert _subir(
        cliente_bd,
        f"{BASE}/{est}/importaciones/previsualizar",
        csv,
        datos=datos_form,
        headers=docente,
    ).status_code == 403
    assert cliente_bd.post(
        f"{BASE}/{est}/plantillas-importacion",
        json={"nombre": "Docente", "mapeo": {"run": "RUN", "nota": "Nota"}},
        headers=docente,
    ).status_code == 403
    assert cliente_bd.get(
        f"{BASE}/{est}/plantillas-importacion", headers=psicosocial
    ).status_code == 403


def test_aislamiento_entre_establecimientos(cliente_bd: TestClient) -> None:
    a = _preparar(cliente_bd, "Liceo A")
    b = _preparar(cliente_bd, "Liceo B")
    respuesta_plantilla = cliente_bd.post(
        f"{BASE}/{a['est']}/plantillas-importacion",
        json={"nombre": "Plan A", "mapeo": {"run": "RUN", "nota": "Nota"}},
    )
    assert respuesta_plantilla.status_code == 201, respuesta_plantilla.text
    plantilla = respuesta_plantilla.json()
    csv = _csv([["RUN", "Nota"], [a["run1"], "6"]])
    mapeo = _mapeo({"run": "RUN", "nota": "Nota"})

    # La plantilla de A no se ve ni se modifica desde B.
    assert cliente_bd.get(f"{BASE}/{b['est']}/plantillas-importacion").json() == []
    assert (
        cliente_bd.patch(
            f"{BASE}/{b['est']}/plantillas-importacion/{plantilla['id']}",
            json={"nombre": "Robada"},
        ).status_code
        == 404
    )
    # El año de A no se importa desde B.
    assert _subir(
        cliente_bd,
        f"{BASE}/{b['est']}/importaciones/previsualizar",
        csv,
        datos={"anio_escolar_id": a["anio"], "mapeo": mapeo},
    ).status_code == 404
