"""Inmutabilidad de los registros append-only.

Las pruebas crean el esquema con ``Base.metadata.create_all``, que no ejecuta
migraciones. Para que los disparadores existan también ahí, se aplican con este
helper. Las migraciones `0004` y `0006` contienen su propia copia (las
migraciones son instantáneas y no deben depender de código que cambia).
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
    """
    CREATE TRIGGER IF NOT EXISTS evidencia_firma_sin_update
    BEFORE UPDATE ON evidencia_firma
    BEGIN
        SELECT RAISE(ABORT, 'evidencia_firma es append-only');
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS evidencia_firma_sin_delete
    BEFORE DELETE ON evidencia_firma
    BEGIN
        SELECT RAISE(ABORT, 'evidencia_firma es append-only');
    END
    """,
)


def aplicar_disparadores(motor: Engine) -> None:
    with motor.begin() as conexion:
        for sentencia in DISPARADORES:
            conexion.exec_driver_sql(sentencia)
