"""asistencia y evaluacion de talleres

Revision ID: 0018_evaluaciones
Revises: 0016_instrumentos (via 0017)
Create Date: 2026-12-14

- `taller.sesion_publica_id`: enlace de asistencia reutilizando F1.6/F1.7.
- `evaluacion`, `evaluacion_estudiante` y `resultado_criterio`: evaluación con
  una versión VALIDADA del instrumento y cálculo de `% de logro` (T3.4).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0018_evaluaciones"
down_revision: str | None = "0017_validacion_utp"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("taller") as batch:
        batch.add_column(sa.Column("sesion_publica_id", sa.String(length=36), nullable=True))
        batch.create_foreign_key(
            op.f("fk_taller_sesion_publica_id_sesion_publica"),
            "sesion_publica",
            ["sesion_publica_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch.create_unique_constraint(
            op.f("uq_taller_sesion_publica_id"), ["sesion_publica_id"]
        )
        batch.create_index(
            op.f("ix_taller_sesion_publica_id"), ["sesion_publica_id"], unique=False
        )

    op.create_table(
        "evaluacion",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("taller_id", sa.String(length=36), nullable=False),
        sa.Column("version_id", sa.String(length=36), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_evaluacion_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_evaluacion_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["taller_id"],
            ["taller.id"],
            name=op.f("fk_evaluacion_taller_id_taller"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["version_id"],
            ["instrumento_version.id"],
            name=op.f("fk_evaluacion_version_id_instrumento_version"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_evaluacion")),
        sa.UniqueConstraint(
            "taller_id", "version_id", name=op.f("uq_evaluacion_taller_id")
        ),
    )
    op.create_index(
        op.f("ix_evaluacion_anio_escolar_id"),
        "evaluacion",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evaluacion_establecimiento_id"),
        "evaluacion",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evaluacion_taller_id"), "evaluacion", ["taller_id"], unique=False
    )
    op.create_index(
        op.f("ix_evaluacion_version_id"), "evaluacion", ["version_id"], unique=False
    )

    op.create_table(
        "evaluacion_estudiante",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("evaluacion_id", sa.String(length=36), nullable=False),
        sa.Column("estudiante_id", sa.String(length=36), nullable=False),
        sa.Column("puntaje_total", sa.Integer(), nullable=False),
        sa.Column("puntaje_maximo", sa.Integer(), nullable=False),
        sa.Column("porcentaje_logro", sa.Float(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_evaluacion_estudiante_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_evaluacion_estudiante_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["estudiante_id"],
            ["estudiante.id"],
            name=op.f("fk_evaluacion_estudiante_estudiante_id_estudiante"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["evaluacion_id"],
            ["evaluacion.id"],
            name=op.f("fk_evaluacion_estudiante_evaluacion_id_evaluacion"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_evaluacion_estudiante")),
        sa.UniqueConstraint(
            "evaluacion_id",
            "estudiante_id",
            name=op.f("uq_evaluacion_estudiante_evaluacion_id"),
        ),
    )
    op.create_index(
        op.f("ix_evaluacion_estudiante_anio_escolar_id"),
        "evaluacion_estudiante",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evaluacion_estudiante_establecimiento_id"),
        "evaluacion_estudiante",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evaluacion_estudiante_estudiante_id"),
        "evaluacion_estudiante",
        ["estudiante_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_evaluacion_estudiante_evaluacion_id"),
        "evaluacion_estudiante",
        ["evaluacion_id"],
        unique=False,
    )

    op.create_table(
        "resultado_criterio",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("evaluacion_estudiante_id", sa.String(length=36), nullable=False),
        sa.Column("criterio_id", sa.String(length=36), nullable=False),
        sa.Column("nivel_id", sa.String(length=36), nullable=True),
        sa.Column("puntaje", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_resultado_criterio_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["criterio_id"],
            ["criterio_instrumento.id"],
            name=op.f("fk_resultado_criterio_criterio_id_criterio_instrumento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_resultado_criterio_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["evaluacion_estudiante_id"],
            ["evaluacion_estudiante.id"],
            name=op.f("fk_resultado_criterio_evaluacion_estudiante_id_evaluacion_estudiante"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["nivel_id"],
            ["nivel_criterio.id"],
            name=op.f("fk_resultado_criterio_nivel_id_nivel_criterio"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_resultado_criterio")),
        sa.UniqueConstraint(
            "evaluacion_estudiante_id",
            "criterio_id",
            name=op.f("uq_resultado_criterio_evaluacion_estudiante_id"),
        ),
    )
    op.create_index(
        op.f("ix_resultado_criterio_anio_escolar_id"),
        "resultado_criterio",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_resultado_criterio_criterio_id"),
        "resultado_criterio",
        ["criterio_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_resultado_criterio_establecimiento_id"),
        "resultado_criterio",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_resultado_criterio_evaluacion_estudiante_id"),
        "resultado_criterio",
        ["evaluacion_estudiante_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_resultado_criterio_nivel_id"),
        "resultado_criterio",
        ["nivel_id"],
        unique=False,
    )


def downgrade() -> None:
    for indice in (
        "ix_resultado_criterio_nivel_id",
        "ix_resultado_criterio_evaluacion_estudiante_id",
        "ix_resultado_criterio_establecimiento_id",
        "ix_resultado_criterio_criterio_id",
        "ix_resultado_criterio_anio_escolar_id",
    ):
        op.drop_index(op.f(indice), table_name="resultado_criterio")
    op.drop_table("resultado_criterio")

    for indice in (
        "ix_evaluacion_estudiante_evaluacion_id",
        "ix_evaluacion_estudiante_estudiante_id",
        "ix_evaluacion_estudiante_establecimiento_id",
        "ix_evaluacion_estudiante_anio_escolar_id",
    ):
        op.drop_index(op.f(indice), table_name="evaluacion_estudiante")
    op.drop_table("evaluacion_estudiante")

    for indice in (
        "ix_evaluacion_version_id",
        "ix_evaluacion_taller_id",
        "ix_evaluacion_establecimiento_id",
        "ix_evaluacion_anio_escolar_id",
    ):
        op.drop_index(op.f(indice), table_name="evaluacion")
    op.drop_table("evaluacion")

    with op.batch_alter_table("taller") as batch:
        batch.drop_index(op.f("ix_taller_sesion_publica_id"))
        batch.drop_constraint(op.f("uq_taller_sesion_publica_id"), type_="unique")
        batch.drop_constraint(
            op.f("fk_taller_sesion_publica_id_sesion_publica"), type_="foreignkey"
        )
        batch.drop_column("sesion_publica_id")
