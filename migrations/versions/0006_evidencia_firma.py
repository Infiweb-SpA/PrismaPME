"""evidencia de firma

Revision ID: 0006_evidencia_firma
Revises: 0005_accesos_publicos
Create Date: 2026-12-14

Evidencia verificable de cada firma (F1.7): hash SHA-256 del acto, timestamp
UTC, IP, dispositivo, método y hash del token. Append-only mediante disparadores:
la inmutabilidad no depende del código.

Nota: los disparadores son de SQLite. Si algún día se migrara el motor (no está
previsto, ADR-010), habría que reimplementarlos como función + trigger.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0006_evidencia_firma"
down_revision: str | None = "0005_accesos_publicos"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DISPARADOR_UPDATE = """
CREATE TRIGGER evidencia_firma_sin_update
BEFORE UPDATE ON evidencia_firma
BEGIN
    SELECT RAISE(ABORT, 'evidencia_firma es append-only');
END
"""

DISPARADOR_DELETE = """
CREATE TRIGGER evidencia_firma_sin_delete
BEFORE DELETE ON evidencia_firma
BEGIN
    SELECT RAISE(ABORT, 'evidencia_firma es append-only');
END
"""


def upgrade() -> None:
    op.create_table(
        "evidencia_firma",
        sa.Column("registro_publico_id", sa.String(length=36), nullable=False),
        sa.Column("sesion_publica_id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("run", sa.String(length=12), nullable=False),
        sa.Column(
            "metodo",
            sa.Enum(
                "PANTALLA",
                "ENLACE",
                name="metodo_firma",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("version_huella", sa.String(length=10), nullable=False),
        sa.Column("hash_sha256", sa.String(length=64), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("ip", sa.String(length=45), nullable=True),
        sa.Column("dispositivo", sa.String(length=300), nullable=False),
        sa.Column("firmado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_evidencia_firma_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["registro_publico_id"],
            ["registro_publico.id"],
            name=op.f("fk_evidencia_firma_registro_publico_id_registro_publico"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["sesion_publica_id"],
            ["sesion_publica.id"],
            name=op.f("fk_evidencia_firma_sesion_publica_id_sesion_publica"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_evidencia_firma")),
        sa.UniqueConstraint(
            "registro_publico_id",
            name=op.f("uq_evidencia_firma_registro_publico_id"),
        ),
    )
    op.create_index(
        op.f("ix_evidencia_firma_anio_escolar_id"),
        "evidencia_firma",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evidencia_firma_establecimiento_id"),
        "evidencia_firma",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evidencia_firma_firmado_en"),
        "evidencia_firma",
        ["firmado_en"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evidencia_firma_hash_sha256"),
        "evidencia_firma",
        ["hash_sha256"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evidencia_firma_sesion_publica_id"),
        "evidencia_firma",
        ["sesion_publica_id"],
        unique=False,
    )

    op.execute(DISPARADOR_UPDATE)
    op.execute(DISPARADOR_DELETE)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS evidencia_firma_sin_delete")
    op.execute("DROP TRIGGER IF EXISTS evidencia_firma_sin_update")

    op.drop_index(
        op.f("ix_evidencia_firma_sesion_publica_id"), table_name="evidencia_firma"
    )
    op.drop_index(op.f("ix_evidencia_firma_hash_sha256"), table_name="evidencia_firma")
    op.drop_index(op.f("ix_evidencia_firma_firmado_en"), table_name="evidencia_firma")
    op.drop_index(
        op.f("ix_evidencia_firma_establecimiento_id"), table_name="evidencia_firma"
    )
    op.drop_index(
        op.f("ix_evidencia_firma_anio_escolar_id"), table_name="evidencia_firma"
    )
    op.drop_table("evidencia_firma")
