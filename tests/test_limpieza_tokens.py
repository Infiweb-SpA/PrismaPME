"""Poda de tokens vencidos (mejora de F1.8)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from conftest import fabrica_de
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text

from prismapme.application import auth
from prismapme.infrastructure.db.models import AccessTokenRevocado, RefreshToken
from prismapme.infrastructure.db.unit_of_work import UnitOfWork
from prismapme.infrastructure.security.tokens import hash_refresh_token


def _login(cliente: TestClient, correo: str, clave: str) -> dict:
    respuesta = cliente.post(
        "/api/auth/login", json={"correo": correo, "clave": clave}
    )
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def test_limpiar_tokens_poda_solo_lo_que_ya_no_sirve(cliente_bd: TestClient) -> None:
    tokens = _login(cliente_bd, "director@liceo.cl", "demo1234")
    usuario = cliente_bd.get("/api/auth/yo").json()["id"]
    ahora = datetime.now(UTC)

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        sesion = uow.requiere_sesion()
        sesion.add_all(
            [
                # Refresh vencido hace 40 días: se poda.
                RefreshToken(
                    usuario_id=usuario,
                    hash_token="a" * 64,
                    expira_en=ahora - timedelta(days=40),
                ),
                # Refresh revocado hace 40 días: se poda.
                RefreshToken(
                    usuario_id=usuario,
                    hash_token="b" * 64,
                    expira_en=ahora + timedelta(days=1),
                    revocado_en=ahora - timedelta(days=40),
                ),
                # Revocado ayer: se conserva para auditar el reuso.
                RefreshToken(
                    usuario_id=usuario,
                    hash_token="c" * 64,
                    expira_en=ahora + timedelta(days=1),
                    revocado_en=ahora - timedelta(days=1),
                ),
                # Access revocado ya vencido: se poda.
                AccessTokenRevocado(
                    jti="j" * 32,
                    usuario_id=usuario,
                    expira_en=ahora - timedelta(minutes=1),
                ),
                # Access revocado que aún no vence: se conserva.
                AccessTokenRevocado(
                    jti="k" * 32,
                    usuario_id=usuario,
                    expira_en=ahora + timedelta(minutes=10),
                ),
            ]
        )
        sesion.flush()

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        limpieza = auth.limpiar_tokens(uow)

    assert limpieza.refresh_eliminados == 2
    assert limpieza.access_eliminados == 1

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        sesion = uow.requiere_sesion()
        hashes = set(sesion.scalars(select(RefreshToken.hash_token)))
        jtis = set(sesion.scalars(select(AccessTokenRevocado.jti)))
        total = sesion.scalar(select(func.count()).select_from(RefreshToken))

    assert hash_refresh_token(str(tokens["refresh_token"])) in hashes
    assert "c" * 64 in hashes
    assert total == 3
    assert jtis == {"k" * 32}


def test_el_script_de_limpieza_es_idempotente(cliente_bd: TestClient) -> None:
    _login(cliente_bd, "director@liceo.cl", "demo1234")

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        primera = auth.limpiar_tokens(uow)
    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        segunda = auth.limpiar_tokens(uow)

    assert primera.refresh_eliminados == 0
    assert segunda.refresh_eliminados == 0
    # La tabla de refresh queda con las dos sesiones vigentes del fixture y del test.
    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        total = uow.requiere_sesion().execute(
            text("select count(*) from refresh_token")
        ).scalar_one()
    assert total == 2


def test_limpiar_tokens_respeta_la_retencion(cliente_bd: TestClient) -> None:
    _login(cliente_bd, "director@liceo.cl", "demo1234")
    usuario = cliente_bd.get("/api/auth/yo").json()["id"]
    ahora = datetime.now(UTC)

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        uow.requiere_sesion().add(
            RefreshToken(
                usuario_id=usuario,
                hash_token="d" * 64,
                expira_en=ahora - timedelta(days=5),
                revocado_en=ahora - timedelta(days=5),
            )
        )
        uow.requiere_sesion().flush()

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        reciente = auth.limpiar_tokens(uow, retencion_dias=30)
    assert reciente.refresh_eliminados == 0

    with UnitOfWork(fabrica_de(cliente_bd)) as uow:
        estricta = auth.limpiar_tokens(uow, retencion_dias=1)
    assert estricta.refresh_eliminados == 1
