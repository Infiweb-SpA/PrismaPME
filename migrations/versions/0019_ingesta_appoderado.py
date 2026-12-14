"""ingesta appoderado

Revision ID: 0019_ingesta_appoderado
Revises: 0018_evaluaciones
Create Date: 2026-12-14

Plantillas de mapeo reutilizables, cabecera de importaciones y registros
académicos importados desde CSV/XLSX de Appoderado (T4.1).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0019_ingesta_appoderado"
down_revision: str | None = "0018_evaluaciones"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "plantilla_importacion",
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("mapeo", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_plantilla_importacion_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_plantilla_importacion")),
        sa.UniqueConstraint(
            "establecimiento_id",
            "nombre",
            name=op.f("uq_plantilla_importacion_establecimiento_id"),
        ),
    )
    op.create_index(
        op.f("ix_plantilla_importacion_establecimiento_id"),
        "plantilla_importacion",
        ["establecimiento_id"],
        unique=False,
    )

    op.create_table(
        "ingesta_appoderado",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("plantilla_id", sa.String(length=36), nullable=True),
        sa.Column("creada_por_id", sa.String(length=36), nullable=True),
        sa.Column("nombre_archivo", sa.String(length=255), nullable=False),
        sa.Column("mapeo", sa.Text(), nullable=False),
        sa.Column("total_filas", sa.Integer(), nullable=False),
        sa.Column("registros_creados", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_ingesta_appoderado_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["creada_por_id"],
            ["usuario.id"],
            name=op.f("fk_ingesta_appoderado_creada_por_id_usuario"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_ingesta_appoderado_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["plantilla_id"],
            ["plantilla_importacion.id"],
            name=op.f("fk_ingesta_appoderado_plantilla_id_plantilla_importacion"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ingesta_appoderado")),
    )
    op.create_index(
        op.f("ix_ingesta_appoderado_anio_escolar_id"),
        "ingesta_appoderado",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_ingesta_appoderado_establecimiento_id"),
        "ingesta_appoderado",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_ingesta_appoderado_plantilla_id"),
        "ingesta_appoderado",
        ["plantilla_id"],
        unique=False,
    )

    op.create_table(
        "registro_academico",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("ingesta_id", sa.String(length=36), nullable=False),
        sa.Column("estudiante_id", sa.String(length=36), nullable=False),
        sa.Column("periodo", sa.String(length=50), nullable=False),
        sa.Column("asignatura", sa.String(length=80), nullable=False),
        sa.Column("nota", sa.Float(), nullable=True),
        sa.Column("asistencia", sa.Float(), nullable=True),
        sa.Column("anotacion", sa.Text(), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_registro_academico_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_registro_academico_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["estudiante_id"],
            ["estudiante.id"],
            name=op.f("fk_registro_academico_estudiante_id_estudiante"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["ingesta_id"],
            ["ingesta_appoderado.id"],
            name=op.f("fk_registro_academico_ingesta_id_ingesta_appoderado"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_registro_academico")),
    )
    op.create_index(
        op.f("ix_registro_academico_anio_escolar_id"),
        "registro_academico",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_registro_academico_establecimiento_id"),
        "registro_academico",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_registro_academico_estudiante_id"),
        "registro_academico",
        ["estudiante_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_registro_academico_ingesta_id"),
        "registro_academico",
        ["ingesta_id"],
        unique=False,
    )


def downgrade() -> None:
    for indice in (
        "ix_registro_academico_ingesta_id",
        "ix_registro_academico_estudiante_id",
        "ix_registro_academico_establecimiento_id",
        "ix_registro_academico_anio_escolar_id",
    ):
        op.drop_index(op.f(indice), table_name="registro_academico")
    op.drop_table("registro_academico")

    for indice in (
        "ix_ingesta_appoderado_plantilla_id",
        "ix_ingesta_appoderado_establecimiento_id",
        "ix_ingesta_appoderado_anio_escolar_id",
    ):
        op.drop_index(op.f(indice), table_name="ingesta_appoderado")
    op.drop_table("ingesta_appoderado")

    op.drop_index(
        op.f("ix_plantilla_importacion_establecimiento_id"),
        table_name="plantilla_importacion",
    )
    op.drop_table("plantilla_importacion")
