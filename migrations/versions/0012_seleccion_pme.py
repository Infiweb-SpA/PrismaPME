"""seleccion anual de estandares

Revision ID: 0012_seleccion_pme
Revises: 0011_catalogo_estandares
Create Date: 2026-12-14

Contenedor `pme_anual` (uno por establecimiento y año) y la selección de
estándares del catálogo (`pme_estandar_seleccionado`), sin duplicados (T2.2).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0012_seleccion_pme"
down_revision: str | None = "0011_catalogo_estandares"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "pme_anual",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_pme_anual_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_pme_anual_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pme_anual")),
        sa.UniqueConstraint(
            "establecimiento_id",
            "anio_escolar_id",
            name=op.f("uq_pme_anual_establecimiento_id"),
        ),
    )
    op.create_index(
        op.f("ix_pme_anual_anio_escolar_id"),
        "pme_anual",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_pme_anual_establecimiento_id"),
        "pme_anual",
        ["establecimiento_id"],
        unique=False,
    )

    op.create_table(
        "pme_estandar_seleccionado",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("pme_anual_id", sa.String(length=36), nullable=False),
        sa.Column("estandar_id", sa.String(length=36), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_pme_estandar_seleccionado_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["estandar_id"],
            ["estandar_indicativo.id"],
            name=op.f("fk_pme_estandar_seleccionado_estandar_id_estandar_indicativo"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f(
                "fk_pme_estandar_seleccionado_establecimiento_id_establecimiento"
            ),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["pme_anual_id"],
            ["pme_anual.id"],
            name=op.f("fk_pme_estandar_seleccionado_pme_anual_id_pme_anual"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pme_estandar_seleccionado")),
        sa.UniqueConstraint(
            "pme_anual_id",
            "estandar_id",
            name=op.f("uq_pme_estandar_seleccionado_pme_anual_id"),
        ),
    )
    op.create_index(
        op.f("ix_pme_estandar_seleccionado_anio_escolar_id"),
        "pme_estandar_seleccionado",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_pme_estandar_seleccionado_establecimiento_id"),
        "pme_estandar_seleccionado",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_pme_estandar_seleccionado_estandar_id"),
        "pme_estandar_seleccionado",
        ["estandar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_pme_estandar_seleccionado_pme_anual_id"),
        "pme_estandar_seleccionado",
        ["pme_anual_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_pme_estandar_seleccionado_pme_anual_id"),
        table_name="pme_estandar_seleccionado",
    )
    op.drop_index(
        op.f("ix_pme_estandar_seleccionado_estandar_id"),
        table_name="pme_estandar_seleccionado",
    )
    op.drop_index(
        op.f("ix_pme_estandar_seleccionado_establecimiento_id"),
        table_name="pme_estandar_seleccionado",
    )
    op.drop_index(
        op.f("ix_pme_estandar_seleccionado_anio_escolar_id"),
        table_name="pme_estandar_seleccionado",
    )
    op.drop_table("pme_estandar_seleccionado")

    op.drop_index(op.f("ix_pme_anual_establecimiento_id"), table_name="pme_anual")
    op.drop_index(op.f("ix_pme_anual_anio_escolar_id"), table_name="pme_anual")
    op.drop_table("pme_anual")
