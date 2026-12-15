"""Pruebas de derivación y seguimiento psicosocial (T5.2, ADR-008)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd, fabrica_de
from fastapi.testclient import TestClient
from sqlalchemy import select

from prismapme.domain.nucleo.rut import calcular_dv
from prismapme.infrastructure.db.models import (
    DerivacionPsicosocial,
    FichaPsicosocial,
    SeguimientoPsicosocial,
)
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

BASE = "/api/establecimientos"


def _rut(numero: int) -> str:
    cuerpo = f"{numero:08d}"
    return f"{cuerpo}-{calcular_dv(cuerpo)}"


def _preparar(cliente: TestClient, nombre: str = "Liceo Psicosocial") -> dict[str, str]:
    est = cliente.post("/api/establecimientos", json={"nombre": nombre}).json()["id"]
    anio = cliente.post(f"{BASE}/{est}/anios", json={"nombre": "2026"}).json()["id"]
    assert cliente.post(f"{BASE}/{est}/anios/{anio}/activar").status_code == 200
    curso = cliente.post(
        f"{BASE}/{est}/cursos",
        json={"anio_escolar_id": anio, "nombre": "7° Básico A"},
    ).json()["id"]
    estudiante = cliente.post(
        f"{BASE}/{est}/estudiantes",
        json={
            "anio_escolar_id": anio,
            "curso_id": curso,
            "run": _rut(20_600_001),
            "nombres": "Ana",
            "apellidos": "Pérez",
        },
    ).json()["id"]
    return {
        "est": est,
        "anio": anio,
        "curso": curso,
        "estudiante": estudiante,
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


def _raiz(cliente: TestClient, datos: dict[str, str]) -> str:
    return f"{BASE}/{datos['est']}/derivaciones-psicosociales"


def test_crear_listar_detalle_cifrado_y_auditoria(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    raiz = _raiz(cliente_bd, datos)

    creada = cliente_bd.post(
        raiz,
        json={
            "anio_escolar_id": datos["anio"],
            "estudiante_id": datos["estudiante"],
            "motivo": "  Seguimiento   por ansiedad  ",
        },
    )
    assert creada.status_code == 201, creada.text
    resumen = creada.json()
    assert resumen["estado"] == "PENDIENTE"
    assert resumen["estudiante_id"] == datos["estudiante"]
    assert resumen["curso"] == "7° Básico A"
    assert "motivo" not in resumen
    assert "ficha" not in resumen
    assert "seguimientos" not in resumen
    derivacion_id = resumen["id"]

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        derivacion_bd = uow.requiere_sesion().get(DerivacionPsicosocial, derivacion_id)
        assert derivacion_bd is not None
        assert derivacion_bd.motivo.startswith("enc:v1:")
        assert "ansiedad" not in derivacion_bd.motivo

    listado = cliente_bd.get(raiz, params={"anio_escolar_id": datos["anio"]})
    assert listado.status_code == 200, listado.text
    filas = listado.json()
    assert len(filas) == 1
    assert filas[0]["id"] == derivacion_id
    assert "motivo" not in filas[0]
    assert "antecedentes" not in filas[0]
    assert (
        len(
            cliente_bd.get(
                raiz,
                params={"anio_escolar_id": datos["anio"], "estado": "PENDIENTE"},
            ).json()
        )
        == 1
    )
    assert (
        cliente_bd.get(
            raiz,
            params={"anio_escolar_id": datos["anio"], "estado": "CERRADA"},
        ).json()
        == []
    )
    assert (
        len(
            cliente_bd.get(
                raiz,
                params={
                    "anio_escolar_id": datos["anio"],
                    "estudiante_id": datos["estudiante"],
                },
            ).json()
        )
        == 1
    )

    detalle = cliente_bd.get(f"{raiz}/{derivacion_id}")
    assert detalle.status_code == 200, detalle.text
    cuerpo = detalle.json()
    assert cuerpo["motivo"] == "Seguimiento por ansiedad"
    assert cuerpo["ficha"] is None
    assert cuerpo["seguimientos"] == []

    ficha = cliente_bd.put(
        f"{raiz}/{derivacion_id}/ficha",
        json={
            "antecedentes": "  Antecedentes   confidenciales ",
            "observaciones": "Observación clínica",
            "plan_intervencion": "Plan de acompañamiento",
        },
    )
    assert ficha.status_code == 200, ficha.text
    assert ficha.json()["antecedentes"] == "Antecedentes confidenciales"
    assert ficha.json()["observaciones"] == "Observación clínica"
    assert ficha.json()["plan_intervencion"] == "Plan de acompañamiento"

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        ficha_bd = uow.requiere_sesion().scalars(
            select(FichaPsicosocial).where(
                FichaPsicosocial.derivacion_id == derivacion_id
            )
        ).one()
        assert ficha_bd.antecedentes.startswith("enc:v1:")
        assert "confidenciales" not in ficha_bd.antecedentes
        assert ficha_bd.observaciones.startswith("enc:v1:")
        assert ficha_bd.plan_intervencion.startswith("enc:v1:")

    actualizada = cliente_bd.put(
        f"{raiz}/{derivacion_id}/ficha",
        json={
            "antecedentes": "Antecedentes actualizados",
            "observaciones": "Nueva observación",
            "plan_intervencion": "",
        },
    )
    assert actualizada.status_code == 200
    assert actualizada.json()["plan_intervencion"] == ""

    seguimiento = cliente_bd.post(
        f"{raiz}/{derivacion_id}/seguimientos",
        json={"fecha": "2026-06-10", "descripcion": "  Sesión   de acogida "},
    )
    assert seguimiento.status_code == 201, seguimiento.text
    assert seguimiento.json()["fecha"] == "2026-06-10"
    assert seguimiento.json()["descripcion"] == "Sesión de acogida"
    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        seguimiento_bd = uow.requiere_sesion().scalars(
            select(SeguimientoPsicosocial).where(
                SeguimientoPsicosocial.derivacion_id == derivacion_id
            )
        ).one()
        assert seguimiento_bd.descripcion.startswith("enc:v1:")
        assert "acogida" not in seguimiento_bd.descripcion

    detalle_final = cliente_bd.get(f"{raiz}/{derivacion_id}").json()
    assert detalle_final["motivo"] == "Seguimiento por ansiedad"
    assert detalle_final["ficha"]["antecedentes"] == "Antecedentes actualizados"
    assert detalle_final["ficha"]["observaciones"] == "Nueva observación"
    assert detalle_final["ficha"]["plan_intervencion"] == ""
    assert len(detalle_final["seguimientos"]) == 1
    assert detalle_final["seguimientos"][0]["descripcion"] == "Sesión de acogida"

    transicion = cliente_bd.patch(
        f"{raiz}/{derivacion_id}", json={"estado": "EN_SEGUIMIENTO"}
    )
    assert transicion.status_code == 200, transicion.text
    assert transicion.json()["estado"] == "EN_SEGUIMIENTO"
    assert "motivo" not in transicion.json()
    cerrada = cliente_bd.patch(f"{raiz}/{derivacion_id}", json={"estado": "CERRADA"})
    assert cerrada.status_code == 200
    assert cerrada.json()["estado"] == "CERRADA"
    reabrir = cliente_bd.patch(
        f"{raiz}/{derivacion_id}", json={"estado": "PENDIENTE"}
    )
    assert reabrir.status_code == 409
    assert "CERRADA a PENDIENTE" in reabrir.json()["detail"]

    auditoria = cliente_bd.get(
        "/api/auditoria", params={"establecimiento_id": datos["est"]}
    ).json()
    acciones = {fila["accion"] for fila in auditoria}
    assert {
        "psicosocial.derivacion.creada",
        "psicosocial.derivaciones.listadas",
        "psicosocial.ficha.leida",
        "psicosocial.ficha.actualizada",
        "psicosocial.seguimiento.creado",
        "psicosocial.derivacion.actualizada",
    } <= acciones
    lecturas = [fila for fila in auditoria if fila["accion"] == "psicosocial.ficha.leida"]
    assert len(lecturas) >= 2
    assert all("ansiedad" not in (fila.get("detalle") or "") for fila in auditoria)

    bloqueado = cliente_bd.delete(
        f"{BASE}/{datos['est']}/estudiantes/{datos['estudiante']}"
    )
    assert bloqueado.status_code == 409
    assert "psicosocial" not in bloqueado.json()["detail"].lower()


def test_permisos_y_aislamiento_psicosocial(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd, "Liceo A")
    raiz = _raiz(cliente_bd, datos)
    psicosocial = _usuario_con_rol(
        cliente_bd, datos["est"], "psico@liceo.cl", "PSICOSOCIAL"
    )
    utp = _usuario_con_rol(cliente_bd, datos["est"], "utp@liceo.cl", "UTP")
    docente = _usuario_con_rol(
        cliente_bd, datos["est"], "docente@liceo.cl", "DOCENTE"
    )
    director = _usuario_con_rol(
        cliente_bd, datos["est"], "director.psico@liceo.cl", "DIRECTOR"
    )

    creada = cliente_bd.post(
        raiz,
        json={
            "anio_escolar_id": datos["anio"],
            "estudiante_id": datos["estudiante"],
            "motivo": "Seguimiento confidencial",
        },
        headers=psicosocial,
    )
    assert creada.status_code == 201, creada.text
    derivacion_id = creada.json()["id"]
    assert cliente_bd.get(
        f"{raiz}/{derivacion_id}", headers=psicosocial
    ).status_code == 200
    assert (
        cliente_bd.patch(
            f"{raiz}/{derivacion_id}",
            json={"estado": "EN_SEGUIMIENTO"},
            headers=psicosocial,
        ).status_code
        == 200
    )

    for cabecera in (utp, docente, director):
        assert (
            cliente_bd.get(
                raiz, params={"anio_escolar_id": datos["anio"]}, headers=cabecera
            ).status_code
            == 403
        )
        assert (
            cliente_bd.get(f"{raiz}/{derivacion_id}", headers=cabecera).status_code
            == 403
        )
        assert (
            cliente_bd.post(
                raiz,
                json={
                    "anio_escolar_id": datos["anio"],
                    "estudiante_id": datos["estudiante"],
                    "motivo": "No permitido",
                },
                headers=cabecera,
            ).status_code
            == 403
        )

    # La nómina general no expone los campos clínicos de la ficha.
    estudiantes = cliente_bd.get(
        f"{BASE}/{datos['est']}/estudiantes",
        params={"anio_escolar_id": datos["anio"]},
    ).json()
    assert estudiantes
    assert not {"motivo", "antecedentes", "observaciones", "ficha"}.intersection(
        estudiantes[0]
    )

    otro = _preparar(cliente_bd, "Liceo B")
    raiz_b = _raiz(cliente_bd, otro)
    assert (
        cliente_bd.get(
            raiz_b,
            params={"anio_escolar_id": datos["anio"]},
        ).status_code
        == 404
    )
    assert cliente_bd.get(f"{raiz_b}/{derivacion_id}").status_code == 404
    assert (
        cliente_bd.post(
            raiz_b,
            json={
                "anio_escolar_id": datos["anio"],
                "estudiante_id": datos["estudiante"],
                "motivo": "Ajeno",
            },
        ).status_code
        == 404
    )
    assert (
        cliente_bd.get(
            raiz_b,
            params={"anio_escolar_id": otro["anio"]},
            headers=psicosocial,
        ).status_code
        == 403
    )


def test_anio_cerrado_y_validaciones(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    raiz = _raiz(cliente_bd, datos)

    for cuerpo in (
        {"anio_escolar_id": datos["anio"], "estudiante_id": datos["estudiante"], "motivo": "   "},
        {"anio_escolar_id": datos["anio"], "estudiante_id": datos["estudiante"], "motivo": ""},
        {"anio_escolar_id": "no-existe", "estudiante_id": datos["estudiante"], "motivo": "x"},
    ):
        respuesta = cliente_bd.post(raiz, json=cuerpo)
        assert respuesta.status_code in {404, 422}, cuerpo

    otra = _preparar(cliente_bd, "Liceo Otro")
    ajeno = cliente_bd.post(
        raiz,
        json={
            "anio_escolar_id": datos["anio"],
            "estudiante_id": otra["estudiante"],
            "motivo": "Estudiante de otro colegio",
        },
    )
    assert ajeno.status_code == 404

    creada = cliente_bd.post(
        raiz,
        json={
            "anio_escolar_id": datos["anio"],
            "estudiante_id": datos["estudiante"],
            "motivo": "Motivo válido",
        },
    )
    assert creada.status_code == 201, creada.text
    derivacion_id = creada.json()["id"]

    assert (
        cliente_bd.put(
            f"{raiz}/{derivacion_id}/ficha",
            json={"antecedentes": "x" * 8001, "observaciones": "", "plan_intervencion": ""},
        ).status_code
        == 422
    )
    assert (
        cliente_bd.post(
            f"{raiz}/{derivacion_id}/seguimientos",
            json={"descripcion": "   "},
        ).status_code
        == 422
    )
    assert (
        cliente_bd.patch(f"{raiz}/{derivacion_id}", json={"estado": "OTRA"}).status_code
        == 422
    )
    assert (
        cliente_bd.get(
            raiz, params={"anio_escolar_id": datos["anio"], "estado": "OTRA"}
        ).status_code
        == 422
    )
    assert (
        cliente_bd.get(f"{raiz}/no-existe").status_code == 404
    )

    assert (
        cliente_bd.post(
            f"{BASE}/{datos['est']}/anios/{datos['anio']}/cerrar"
        ).status_code
        == 200
    )
    assert (
        cliente_bd.get(
            raiz, params={"anio_escolar_id": datos["anio"]}
        ).status_code
        == 200
    )
    assert cliente_bd.get(f"{raiz}/{derivacion_id}").status_code == 200
    assert (
        cliente_bd.post(
            raiz,
            json={
                "anio_escolar_id": datos["anio"],
                "estudiante_id": datos["estudiante"],
                "motivo": "Cerrado",
            },
        ).status_code
        == 409
    )
    assert (
        cliente_bd.patch(
            f"{raiz}/{derivacion_id}", json={"estado": "CERRADA"}
        ).status_code
        == 409
    )
    assert (
        cliente_bd.put(
            f"{raiz}/{derivacion_id}/ficha",
            json={"antecedentes": "No", "observaciones": "", "plan_intervencion": ""},
        ).status_code
        == 409
    )
    assert (
        cliente_bd.post(
            f"{raiz}/{derivacion_id}/seguimientos",
            json={"descripcion": "No"},
        ).status_code
        == 409
    )
