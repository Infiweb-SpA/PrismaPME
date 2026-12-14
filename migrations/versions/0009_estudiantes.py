"""estudiantes

Revision ID: 0009_estudiantes
Revises: 0008_cursos
Create Date: 2026-12-14

Nómina de estudiantes por año y curso (T2.0.2). RUN único dentro del año y FK
`RESTRICT` al curso: un curso con estudiantes no se puede eliminar.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0009_estudiantes"
down_revision: str | None = "0008_cursos"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "estudiante",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("curso_id", sa.String(length=36), nullable=False),
        sa.Column("run", sa.String(length=12), nullable=False),
        sa.Column("nombres", sa.String(length=120), nullable=False),
        sa.Column("apellidos", sa.String(length=120), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_estudiante_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["curso_id"],
            ["curso.id"],
            name=op.f("fk_estudiante_curso_id_curso"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_estudiante_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_estudiante")),
        sa.UniqueConstraint(
            "anio_escolar_id", "run", name=op.f("uq_estudiante_anio_escolar_id")
        ),
    )
    op.create_index(
        op.f("ix_estudiante_anio_escolar_id"),
        "estudiante",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_estudiante_curso_id"), "estudiante", ["curso_id"], unique=False
    )
    op.create_index(
        op.f("ix_estudiante_establecimiento_id"),
        "estudiante",
        ["establecimiento_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_estudiante_establecimiento_id"), table_name="estudiante")
    op.drop_index(op.f("ix_estudiante_curso_id"), table_name="estudiante")
    op.drop_index(op.f("ix_estudiante_anio_escolar_id"), table_name="estudiante")
    op.drop_table("estudiante")
