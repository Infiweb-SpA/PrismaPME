"""Pruebas de configuración de reglas de alerta (T5.0)."""

from __future__ import annotations

from conftest import cabecera_de, crear_usuario_en_bd
from fastapi.testclient import TestClient

BASE = "/api/establecimientos"


def _preparar(cliente: TestClient, nombre: str = "Liceo Alertas") -> dict[str, str]:
    est = cliente.post("/api/establecimientos", json={"nombre": nombre}).json()["id"]
    anio = cliente.post(f"{BASE}/{est}/anios", json={"nombre": "2026"}).json()["id"]
    assert cliente.post(f"{BASE}/{est}/anios/{anio}/activar").status_code == 200
    return {"est": est, "anio": anio}


def _payload(anio: str, nombre: str = "Alerta de prueba", **extra: object) -> dict:
    cuerpo: dict[str, object] = {
        "anio_escolar_id": anio,
        "nombre": nombre,
        "tipo": "BRECHA_ACADEMICA",
        "operador": "MENOR_QUE",
        "umbral": 4.5,
        "destinatario": "UTP",
    }
    cuerpo.update(extra)
    return cuerpo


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


def test_crear_listar_filtrar_y_auditar_reglas(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]

    creada = cliente_bd.post(
        f"{BASE}/{est}/reglas-alerta",
        json=_payload(
            anio,
            "  Alerta   asistencia ",
            descripcion="  Avisar   a UTP ",
            umbral=85.556,
        ),
    )
    assert creada.status_code == 201, creada.text
    regla = creada.json()
    assert regla["nombre"] == "Alerta asistencia"
    assert regla["descripcion"] == "Avisar a UTP"
    assert regla["tipo"] == "BRECHA_ACADEMICA"
    assert regla["operador"] == "MENOR_QUE"
    assert regla["umbral"] == 85.56
    assert regla["destinatario"] == "UTP"
    assert regla["activa"] is True

    por_defecto = cliente_bd.post(
        f"{BASE}/{est}/reglas-alerta",
        json={
            "anio_escolar_id": anio,
            "nombre": "DIA bajo",
            "tipo": "BRECHA_DIA",
            "umbral": 50,
            "destinatario": "DIRECTOR",
        },
    )
    assert por_defecto.status_code == 201, por_defecto.text
    assert por_defecto.json()["operador"] == "MENOR_O_IGUAL"
    assert por_defecto.json()["activa"] is True

    inactiva = cliente_bd.post(
        f"{BASE}/{est}/reglas-alerta",
        json=_payload(
            anio,
            "Convivencia",
            tipo="CONVIVENCIA",
            operador="MAYOR_QUE",
            umbral=3,
            destinatario="PSICOSOCIAL",
            activa=False,
        ),
    )
    assert inactiva.status_code == 201, inactiva.text

    duplicada = cliente_bd.post(
        f"{BASE}/{est}/reglas-alerta",
        json=_payload(anio, "ALERTA ASISTENCIA"),
    )
    assert duplicada.status_code == 409
    assert "Ya existe una regla de alerta" in duplicada.json()["detail"]

    todas = cliente_bd.get(f"{BASE}/{est}/reglas-alerta").json()
    assert [fila["nombre"] for fila in todas] == [
        "Alerta asistencia",
        "Convivencia",
        "DIA bajo",
    ]
    por_anio = cliente_bd.get(
        f"{BASE}/{est}/reglas-alerta", params={"anio_escolar_id": anio}
    ).json()
    assert len(por_anio) == 3
    assert len(
        cliente_bd.get(
            f"{BASE}/{est}/reglas-alerta",
            params={"anio_escolar_id": anio, "tipo": "BRECHA_ACADEMICA"},
        ).json()
    ) == 1
    assert len(
        cliente_bd.get(
            f"{BASE}/{est}/reglas-alerta",
            params={"anio_escolar_id": anio, "destinatario": "PSICOSOCIAL"},
        ).json()
    ) == 1
    activas = cliente_bd.get(
        f"{BASE}/{est}/reglas-alerta",
        params={"anio_escolar_id": anio, "activa": True},
    ).json()
    assert len(activas) == 2
    inactivas = cliente_bd.get(
        f"{BASE}/{est}/reglas-alerta",
        params={"anio_escolar_id": anio, "activa": False},
    ).json()
    assert [fila["nombre"] for fila in inactivas] == ["Convivencia"]

    detalle = cliente_bd.get(f"{BASE}/{est}/reglas-alerta/{regla['id']}")
    assert detalle.status_code == 200
    assert detalle.json()["id"] == regla["id"]

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": est}
        ).json()
    }
    assert "regla_alerta.creada" in acciones


def test_actualizar_y_eliminar_regla(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    primera = cliente_bd.post(
        f"{BASE}/{est}/reglas-alerta", json=_payload(anio, "Notas bajas")
    ).json()
    segunda = cliente_bd.post(
        f"{BASE}/{est}/reglas-alerta",
        json=_payload(anio, "Asistencia baja", tipo="BRECHA_DIA"),
    ).json()
    ruta = f"{BASE}/{est}/reglas-alerta/{primera['id']}"

    actualizada = cliente_bd.patch(
        ruta,
        json={
            "nombre": "Notas muy bajas",
            "descripcion": "Nueva descripción",
            "tipo": "HABILIDAD",
            "operador": "MAYOR_QUE",
            "umbral": 70,
            "destinatario": "DOCENTE",
            "activa": False,
        },
    )
    assert actualizada.status_code == 200, actualizada.text
    cuerpo = actualizada.json()
    assert cuerpo["nombre"] == "Notas muy bajas"
    assert cuerpo["descripcion"] == "Nueva descripción"
    assert cuerpo["tipo"] == "HABILIDAD"
    assert cuerpo["operador"] == "MAYOR_QUE"
    assert cuerpo["umbral"] == 70.0
    assert cuerpo["destinatario"] == "DOCENTE"
    assert cuerpo["activa"] is False

    choque = cliente_bd.patch(ruta, json={"nombre": "asistencia baja"})
    assert choque.status_code == 409

    sin_cambios = cliente_bd.patch(ruta, json={})
    assert sin_cambios.status_code == 200
    assert sin_cambios.json()["nombre"] == "Notas muy bajas"

    assert cliente_bd.delete(ruta).status_code == 204
    assert cliente_bd.get(ruta).status_code == 404
    assert cliente_bd.delete(ruta).status_code == 404
    restantes = cliente_bd.get(
        f"{BASE}/{est}/reglas-alerta", params={"anio_escolar_id": anio}
    ).json()
    assert [fila["id"] for fila in restantes] == [segunda["id"]]

    acciones = {
        fila["accion"]
        for fila in cliente_bd.get(
            "/api/auditoria", params={"establecimiento_id": est}
        ).json()
    }
    assert {"regla_alerta.actualizada", "regla_alerta.eliminada"} <= acciones


def test_validaciones_y_anio_ajeno(cliente_bd: TestClient) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]

    for cambios in (
        {"umbral": 100.1},
        {"umbral": -1},
        {"tipo": "OTRA"},
        {"operador": "IGUAL"},
        {"destinatario": "SOSTENEDOR"},
        {"nombre": "A"},
        {"descripcion": "x" * 1001},
    ):
        respuesta = cliente_bd.post(
            f"{BASE}/{est}/reglas-alerta",
            json=_payload(anio, **cambios),
        )
        assert respuesta.status_code == 422, cambios

    anio_inexistente = cliente_bd.post(
        f"{BASE}/{est}/reglas-alerta",
        json=_payload("no-existe"),
    )
    assert anio_inexistente.status_code == 404

    otro = _preparar(cliente_bd, "Liceo Otro")
    ajeno = cliente_bd.post(
        f"{BASE}/{est}/reglas-alerta",
        json=_payload(otro["anio"]),
    )
    assert ajeno.status_code == 404
    assert (
        cliente_bd.get(
            f"{BASE}/{est}/reglas-alerta",
            params={"anio_escolar_id": otro["anio"]},
        ).status_code
        == 404
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{est}/reglas-alerta", params={"tipo": "INVALIDA"}
        ).status_code
        == 422
    )
    assert cliente_bd.get(f"{BASE}/{est}/reglas-alerta").json() == []


def test_anio_cerrado_bloquea_escritura_pero_no_lectura(
    cliente_bd: TestClient,
) -> None:
    datos = _preparar(cliente_bd)
    est, anio = datos["est"], datos["anio"]
    regla = cliente_bd.post(
        f"{BASE}/{est}/reglas-alerta", json=_payload(anio)
    ).json()
    assert cliente_bd.post(f"{BASE}/{est}/anios/{anio}/cerrar").status_code == 200
    ruta = f"{BASE}/{est}/reglas-alerta/{regla['id']}"

    assert (
        cliente_bd.get(
            f"{BASE}/{est}/reglas-alerta", params={"anio_escolar_id": anio}
        ).status_code
        == 200
    )
    assert cliente_bd.get(ruta).status_code == 200
    assert (
        cliente_bd.post(
            f"{BASE}/{est}/reglas-alerta", json=_payload(anio, "Otra regla")
        ).status_code
        == 409
    )
    assert cliente_bd.patch(ruta, json={"activa": False}).status_code == 409
    assert cliente_bd.delete(ruta).status_code == 409


def test_permisos_y_aislamiento_entre_establecimientos(
    cliente_bd: TestClient,
) -> None:
    datos = _preparar(cliente_bd, "Liceo A")
    est, anio = datos["est"], datos["anio"]
    regla = cliente_bd.post(
        f"{BASE}/{est}/reglas-alerta", json=_payload(anio, "Regla A")
    ).json()
    utp = _usuario_con_rol(cliente_bd, est, "utp.alertas@liceo.cl", "UTP")
    director = _usuario_con_rol(
        cliente_bd, est, "director.alertas@liceo.cl", "DIRECTOR"
    )
    docente = _usuario_con_rol(
        cliente_bd, est, "docente.alertas@liceo.cl", "DOCENTE"
    )
    psicosocial = _usuario_con_rol(
        cliente_bd, est, "psico.alertas@liceo.cl", "PSICOSOCIAL"
    )

    ruta = f"{BASE}/{est}/reglas-alerta/{regla['id']}"
    creada_utp = cliente_bd.post(
        f"{BASE}/{est}/reglas-alerta",
        json=_payload(anio, "Regla UTP"),
        headers=utp,
    )
    assert creada_utp.status_code == 201, creada_utp.text
    ruta_utp = f"{BASE}/{est}/reglas-alerta/{creada_utp.json()['id']}"
    assert (
        cliente_bd.patch(
            ruta_utp, json={"activa": False}, headers=utp
        ).status_code
        == 200
    )
    assert cliente_bd.delete(ruta_utp, headers=utp).status_code == 204

    for cabecera in (director, docente, psicosocial):
        assert cliente_bd.get(ruta, headers=cabecera).status_code == 200
        assert (
            cliente_bd.get(
                f"{BASE}/{est}/reglas-alerta",
                params={"anio_escolar_id": anio},
                headers=cabecera,
            ).status_code
            == 200
        )
        assert (
            cliente_bd.post(
                f"{BASE}/{est}/reglas-alerta",
                json=_payload(anio, "No permitida"),
                headers=cabecera,
            ).status_code
            == 403
        )
        assert (
            cliente_bd.patch(
                ruta, json={"activa": False}, headers=cabecera
            ).status_code
            == 403
        )
        assert cliente_bd.delete(ruta, headers=cabecera).status_code == 403

    otro = _preparar(cliente_bd, "Liceo B")
    est_b = otro["est"]
    assert (
        cliente_bd.get(f"{BASE}/{est_b}/reglas-alerta/{regla['id']}").status_code
        == 404
    )
    assert (
        cliente_bd.patch(
            f"{BASE}/{est_b}/reglas-alerta/{regla['id']}",
            json={"activa": False},
        ).status_code
        == 404
    )
    assert (
        cliente_bd.delete(
            f"{BASE}/{est_b}/reglas-alerta/{regla['id']}"
        ).status_code
        == 404
    )
    assert cliente_bd.get(f"{BASE}/{est_b}/reglas-alerta").json() == []
    assert (
        cliente_bd.get(
            f"{BASE}/{est_b}/reglas-alerta",
            params={"anio_escolar_id": anio},
        ).status_code
        == 404
    )
    assert (
        cliente_bd.get(
            f"{BASE}/{est_b}/reglas-alerta", headers=utp
        ).status_code
        == 403
    )
