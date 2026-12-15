"""reglas de alerta por anio

Revision ID: 0021_reglas_alerta
Revises: 0020_resultados_dia
Create Date: 2026-12-15

Configuración de reglas de alerta por establecimiento y año escolar: tipo,
operador, umbral 0..100, destinatario por rol y activación (T5.0).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0021_reglas_alerta"
down_revision: str | None = "0020_resultados_dia"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "regla_alerta",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("nombre", sa.String(length=160), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column(
            "tipo",
            sa.Enum(
                "BRECHA_ACADEMICA",
                "BRECHA_DIA",
                "HABILIDAD",
                "CONVIVENCIA",
                name="tipo_alerta",
                native_enum=False,
                create_constraint=True,
                length=25,
            ),
            nullable=False,
        ),
        sa.Column(
            "operador",
            sa.Enum(
                "MENOR_QUE",
                "MENOR_O_IGUAL",
                "MAYOR_QUE",
                "MAYOR_O_IGUAL",
                name="operador_alerta",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("umbral", sa.Float(), nullable=False),
        sa.Column(
            "destinatario",
            sa.Enum(
                "DIRECTOR",
                "UTP",
                "DOCENTE",
                "PSICOSOCIAL",
                name="destinatario_alerta",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("activa", sa.Boolean(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_regla_alerta_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_regla_alerta_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_regla_alerta")),
        sa.UniqueConstraint(
            "anio_escolar_id",
            "nombre",
            name=op.f("uq_regla_alerta_anio_escolar_id"),
        ),
    )
    op.create_index(
        op.f("ix_regla_alerta_anio_escolar_id"),
        "regla_alerta",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_regla_alerta_establecimiento_id"),
        "regla_alerta",
        ["establecimiento_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_regla_alerta_establecimiento_id"), table_name="regla_alerta"
    )
    op.drop_index(
        op.f("ix_regla_alerta_anio_escolar_id"), table_name="regla_alerta"
    )
    op.drop_table("regla_alerta")
