"""alertas generadas por reglas

Revision ID: 0022_alertas
Revises: 0021_reglas_alerta
Create Date: 2026-12-15

Alertas generadas por el motor de reglas: una por regla, estudiante y período
(T5.1), con snapshot de umbral/operador/destinatario, estado, mensaje y
sugerencia.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0022_alertas"
down_revision: str | None = "0021_reglas_alerta"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "alerta",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("regla_id", sa.String(length=36), nullable=False),
        sa.Column("estudiante_id", sa.String(length=36), nullable=False),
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
        sa.Column("periodo", sa.String(length=80), nullable=False),
        sa.Column("valor", sa.Float(), nullable=False),
        sa.Column("umbral", sa.Float(), nullable=False),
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
        sa.Column(
            "estado",
            sa.Enum(
                "ABIERTA",
                "EN_REVISION",
                "RESUELTA",
                "DESCARTADA",
                name="estado_alerta",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("mensaje", sa.String(length=500), nullable=False),
        sa.Column("sugerencia", sa.Text(), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_alerta_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_alerta_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["estudiante_id"],
            ["estudiante.id"],
            name=op.f("fk_alerta_estudiante_id_estudiante"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["regla_id"],
            ["regla_alerta.id"],
            name=op.f("fk_alerta_regla_id_regla_alerta"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_alerta")),
        sa.UniqueConstraint(
            "regla_id",
            "estudiante_id",
            "periodo",
            name=op.f("uq_alerta_regla_id"),
        ),
    )
    op.create_index(
        op.f("ix_alerta_anio_escolar_id"), "alerta", ["anio_escolar_id"], unique=False
    )
    op.create_index(
        op.f("ix_alerta_establecimiento_id"),
        "alerta",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_alerta_estudiante_id"), "alerta", ["estudiante_id"], unique=False
    )
    op.create_index(
        op.f("ix_alerta_regla_id"), "alerta", ["regla_id"], unique=False
    )


def downgrade() -> None:
    for indice in (
        "ix_alerta_regla_id",
        "ix_alerta_estudiante_id",
        "ix_alerta_establecimiento_id",
        "ix_alerta_anio_escolar_id",
    ):
        op.drop_index(op.f(indice), table_name="alerta")
    op.drop_table("alerta")
