"""cursos

Revision ID: 0008_cursos
Revises: 0007_revocacion_access
Create Date: 2026-12-14

Primer slice de la nómina (T2.0.1). Un curso pertenece a un año escolar y a un
establecimiento; el nombre es único dentro del año.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0008_cursos"
down_revision: str | None = "0007_revocacion_access"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "curso",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("nombre", sa.String(length=80), nullable=False),
        sa.Column("nivel", sa.String(length=40), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_curso_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_curso_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_curso")),
        sa.UniqueConstraint(
            "anio_escolar_id", "nombre", name=op.f("uq_curso_anio_escolar_id")
        ),
    )
    op.create_index(
        op.f("ix_curso_anio_escolar_id"), "curso", ["anio_escolar_id"], unique=False
    )
    op.create_index(
        op.f("ix_curso_establecimiento_id"),
        "curso",
        ["establecimiento_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_curso_establecimiento_id"), table_name="curso")
    op.drop_index(op.f("ix_curso_anio_escolar_id"), table_name="curso")
    op.drop_table("curso")
