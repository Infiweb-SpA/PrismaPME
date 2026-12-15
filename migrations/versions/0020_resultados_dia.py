"""resultados de los 3 hitos anuales dia

Revision ID: 0020_resultados_dia
Revises: 0019_ingesta_appoderado
Create Date: 2026-12-15

Un resultado por estudiante, hito (inicial/intermedio/final) y año, con
puntaje global y/o puntajes por indicador (T4.2).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0020_resultados_dia"
down_revision: str | None = "0019_ingesta_appoderado"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "resultado_dia",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("estudiante_id", sa.String(length=36), nullable=False),
        sa.Column(
            "hito",
            sa.Enum(
                "INICIAL",
                "INTERMEDIO",
                "FINAL",
                name="hito_dia",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("puntaje_global", sa.Float(), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_resultado_dia_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_resultado_dia_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["estudiante_id"],
            ["estudiante.id"],
            name=op.f("fk_resultado_dia_estudiante_id_estudiante"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_resultado_dia")),
        sa.UniqueConstraint(
            "anio_escolar_id",
            "estudiante_id",
            "hito",
            name=op.f("uq_resultado_dia_anio_escolar_id"),
        ),
    )
    op.create_index(
        op.f("ix_resultado_dia_anio_escolar_id"),
        "resultado_dia",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_resultado_dia_establecimiento_id"),
        "resultado_dia",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_resultado_dia_estudiante_id"),
        "resultado_dia",
        ["estudiante_id"],
        unique=False,
    )

    op.create_table(
        "resultado_dia_indicador",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("resultado_dia_id", sa.String(length=36), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("puntaje", sa.Float(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_resultado_dia_indicador_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f(
                "fk_resultado_dia_indicador_establecimiento_id_establecimiento"
            ),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["resultado_dia_id"],
            ["resultado_dia.id"],
            name=op.f("fk_resultado_dia_indicador_resultado_dia_id_resultado_dia"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_resultado_dia_indicador")),
        sa.UniqueConstraint(
            "resultado_dia_id",
            "nombre",
            name=op.f("uq_resultado_dia_indicador_resultado_dia_id"),
        ),
    )
    op.create_index(
        op.f("ix_resultado_dia_indicador_anio_escolar_id"),
        "resultado_dia_indicador",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_resultado_dia_indicador_establecimiento_id"),
        "resultado_dia_indicador",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_resultado_dia_indicador_resultado_dia_id"),
        "resultado_dia_indicador",
        ["resultado_dia_id"],
        unique=False,
    )


def downgrade() -> None:
    for indice in (
        "ix_resultado_dia_indicador_resultado_dia_id",
        "ix_resultado_dia_indicador_establecimiento_id",
        "ix_resultado_dia_indicador_anio_escolar_id",
    ):
        op.drop_index(op.f(indice), table_name="resultado_dia_indicador")
    op.drop_table("resultado_dia_indicador")

    for indice in (
        "ix_resultado_dia_estudiante_id",
        "ix_resultado_dia_establecimiento_id",
        "ix_resultado_dia_anio_escolar_id",
    ):
        op.drop_index(op.f(indice), table_name="resultado_dia")
    op.drop_table("resultado_dia")
