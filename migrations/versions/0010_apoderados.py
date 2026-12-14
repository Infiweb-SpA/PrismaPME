"""apoderados y vinculos

Revision ID: 0010_apoderados
Revises: 0009_estudiantes
Create Date: 2026-12-14

Apoderados del establecimiento y vínculo N:M con estudiantes (T2.0.3). El RUN
del apoderado es único por establecimiento; el vínculo guarda parentesco y si
es titular. Borrar un estudiante arrastra sus vínculos; un apoderado con
vínculos no se puede eliminar (`RESTRICT`).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0010_apoderados"
down_revision: str | None = "0009_estudiantes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "apoderado",
        sa.Column("run", sa.String(length=12), nullable=False),
        sa.Column("nombres", sa.String(length=120), nullable=False),
        sa.Column("apellidos", sa.String(length=120), nullable=False),
        sa.Column("correo", sa.String(length=254), nullable=True),
        sa.Column("telefono", sa.String(length=30), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_apoderado_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_apoderado")),
        sa.UniqueConstraint(
            "establecimiento_id", "run", name=op.f("uq_apoderado_establecimiento_id")
        ),
    )
    op.create_index(
        op.f("ix_apoderado_establecimiento_id"),
        "apoderado",
        ["establecimiento_id"],
        unique=False,
    )

    op.create_table(
        "estudiante_apoderado",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("estudiante_id", sa.String(length=36), nullable=False),
        sa.Column("apoderado_id", sa.String(length=36), nullable=False),
        sa.Column("parentesco", sa.String(length=40), nullable=False),
        sa.Column("es_titular", sa.Boolean(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_estudiante_apoderado_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["apoderado_id"],
            ["apoderado.id"],
            name=op.f("fk_estudiante_apoderado_apoderado_id_apoderado"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_estudiante_apoderado_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["estudiante_id"],
            ["estudiante.id"],
            name=op.f("fk_estudiante_apoderado_estudiante_id_estudiante"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_estudiante_apoderado")),
        sa.UniqueConstraint(
            "estudiante_id",
            "apoderado_id",
            name=op.f("uq_estudiante_apoderado_estudiante_id"),
        ),
    )
    op.create_index(
        op.f("ix_estudiante_apoderado_anio_escolar_id"),
        "estudiante_apoderado",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_estudiante_apoderado_apoderado_id"),
        "estudiante_apoderado",
        ["apoderado_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_estudiante_apoderado_establecimiento_id"),
        "estudiante_apoderado",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_estudiante_apoderado_estudiante_id"),
        "estudiante_apoderado",
        ["estudiante_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_estudiante_apoderado_estudiante_id"),
        table_name="estudiante_apoderado",
    )
    op.drop_index(
        op.f("ix_estudiante_apoderado_establecimiento_id"),
        table_name="estudiante_apoderado",
    )
    op.drop_index(
        op.f("ix_estudiante_apoderado_apoderado_id"),
        table_name="estudiante_apoderado",
    )
    op.drop_index(
        op.f("ix_estudiante_apoderado_anio_escolar_id"),
        table_name="estudiante_apoderado",
    )
    op.drop_table("estudiante_apoderado")

    op.drop_index(op.f("ix_apoderado_establecimiento_id"), table_name="apoderado")
    op.drop_table("apoderado")
