"""núcleo inicial: establecimiento y año escolar

Revision ID: 0001_nucleo_inicial
Revises: -
Create Date: 2026-12-09

Crea el alcance raíz del sistema (ADR-001) y el ciclo anual (ADR-002).
El CRUD y las reglas de negocio llegan en F1.1.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0001_nucleo_inicial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "establecimiento",
        sa.Column("nombre", sa.String(length=200), nullable=False),
        sa.Column("rut", sa.String(length=12), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_establecimiento")),
        sa.UniqueConstraint("rut", name=op.f("uq_establecimiento_rut")),
    )

    op.create_table(
        "anio_escolar",
        sa.Column("nombre", sa.String(length=20), nullable=False),
        sa.Column(
            "estado",
            sa.Enum(
                "PLANIFICACION",
                "ACTIVO",
                "CERRADO",
                name="estado_anio_escolar",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("fecha_inicio", sa.Date(), nullable=True),
        sa.Column("fecha_fin", sa.Date(), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_anio_escolar_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_anio_escolar")),
        sa.UniqueConstraint(
            "establecimiento_id",
            "nombre",
            name=op.f("uq_anio_escolar_establecimiento_id"),
        ),
    )
    op.create_index(
        op.f("ix_anio_escolar_establecimiento_id"),
        "anio_escolar",
        ["establecimiento_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_anio_escolar_establecimiento_id"), table_name="anio_escolar")
    op.drop_table("anio_escolar")
    op.drop_table("establecimiento")
