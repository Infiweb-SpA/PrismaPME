"""talleres y salidas

Revision ID: 0015_talleres
Revises: 0014_planes_locales
Create Date: 2026-12-14

Talleres y salidas pedagógicas vinculados a una acción PME del mismo año (T3.1).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0015_talleres"
down_revision: str | None = "0014_planes_locales"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "taller",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("accion_pme_id", sa.String(length=36), nullable=False),
        sa.Column(
            "tipo",
            sa.Enum(
                "TALLER",
                "SALIDA",
                name="tipo_taller",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("nombre", sa.String(length=200), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("fecha_inicio", sa.Date(), nullable=True),
        sa.Column("fecha_fin", sa.Date(), nullable=True),
        sa.Column("lugar", sa.String(length=160), nullable=False),
        sa.Column("responsable", sa.String(length=120), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["accion_pme_id"],
            ["pme_accion.id"],
            name=op.f("fk_taller_accion_pme_id_pme_accion"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_taller_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_taller_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_taller")),
    )
    op.create_index(
        op.f("ix_taller_accion_pme_id"), "taller", ["accion_pme_id"], unique=False
    )
    op.create_index(
        op.f("ix_taller_anio_escolar_id"), "taller", ["anio_escolar_id"], unique=False
    )
    op.create_index(
        op.f("ix_taller_establecimiento_id"),
        "taller",
        ["establecimiento_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_taller_establecimiento_id"), table_name="taller")
    op.drop_index(op.f("ix_taller_anio_escolar_id"), table_name="taller")
    op.drop_index(op.f("ix_taller_accion_pme_id"), table_name="taller")
    op.drop_table("taller")
