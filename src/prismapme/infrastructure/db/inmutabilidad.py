"""Inmutabilidad del registro de auditoría.

Las pruebas crean el esquema con ``Base.metadata.create_all``, que no ejecuta
migraciones. Para que los disparadores existan también ahí, se aplican con este
helper. La migración `0004` contiene su propia copia (las migraciones son
instantáneas y no deben depender de código que cambia).
"""

from __future__ import annotations

from sqlalchemy import Engine

DISPARADORES: tuple[str, ...] = (
    """
    CREATE TRIGGER IF NOT EXISTS audit_logs_sin_update
    BEFORE UPDATE ON audit_logs
    BEGIN
        SELECT RAISE(ABORT, 'audit_logs es append-only');
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS audit_logs_sin_delete
    BEFORE DELETE ON audit_logs
    BEGIN
        SELECT RAISE(ABORT, 'audit_logs es append-only');
    END
    """,
)


def aplicar_disparadores_auditoria(motor: Engine) -> None:
    with motor.begin() as conexion:
        for sentencia in DISPARADORES:
            conexion.exec_driver_sql(sentencia)
