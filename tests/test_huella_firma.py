"""Pruebas de la huella SHA-256 canónica de una firma (F1.7)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

from prismapme.domain.firmas.huella import (
    VERSION_HUELLA,
    calcular_huella,
    construir_carga,
    momento_en_texto,
)

MOMENTO = datetime(2026, 12, 14, 12, 30, 45, 123456, tzinfo=UTC)


def _carga(**cambios: object) -> dict[str, object]:
    datos: dict[str, object] = {
        "version": VERSION_HUELLA,
        "evidencia_id": "ev-1",
        "registro_id": "reg-1",
        "sesion_id": "ses-1",
        "establecimiento_id": "est-1",
        "anio_escolar_id": "anio-1",
        "tipo": "SALIDA",
        "titulo": "Salida al museo",
        "run": "12345678-5",
        "nombre": "Ana Pérez",
        "metodo": "ENLACE",
        "ip": "10.0.0.5",
        "dispositivo": "Android 14",
        "token_hash": "a" * 64,
        "firmado_en": MOMENTO,
    }
    datos.update(cambios)
    return construir_carga(**datos)  # type: ignore[arg-type]


def test_la_misma_carga_produce_la_misma_huella() -> None:
    assert calcular_huella(_carga()) == calcular_huella(_carga())


def test_cambiar_cualquier_campo_cambia_la_huella() -> None:
    original = calcular_huella(_carga())

    assert calcular_huella(_carga(nombre="Otra Persona")) != original
    assert calcular_huella(_carga(titulo="Otra actividad")) != original
    assert calcular_huella(_carga(ip="10.0.0.6")) != original
    assert calcular_huella(_carga(metodo="PANTALLA")) != original
    assert calcular_huella(_carga(firmado_en=MOMENTO + timedelta(seconds=1))) != original


def test_el_mismo_instante_en_otra_zona_produce_la_misma_huella() -> None:
    otra_zona = MOMENTO.astimezone(timezone(timedelta(hours=-3)))

    assert otra_zona.utcoffset() != MOMENTO.utcoffset()
    assert calcular_huella(_carga(firmado_en=otra_zona)) == calcular_huella(_carga())


def test_el_texto_del_momento_es_utc_con_microsegundos() -> None:
    texto = momento_en_texto(
        MOMENTO.astimezone(timezone(timedelta(hours=-3)))
    )

    assert texto == "2026-12-14T12:30:45.123456Z"


def test_la_ip_ausente_no_confunde_la_carga() -> None:
    assert calcular_huella(_carga(ip=None)) == calcular_huella(_carga(ip=""))
