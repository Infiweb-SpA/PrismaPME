"""acciones pme

Revision ID: 0013_acciones_pme
Revises: 0012_seleccion_pme
Create Date: 2026-12-14

Acciones del PME vinculadas a un estándar seleccionado del año (T2.3): nombre,
descripción, meta, responsable, plazos, presupuesto en CLP entero y requisito
de evidencia (sin adjuntos todavía). FK `RESTRICT` al estándar seleccionado: un
estándar con acciones no se puede retirar de la selección.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0013_acciones_pme"
down_revision: str | None = "0012_seleccion_pme"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "pme_accion",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("estandar_seleccionado_id", sa.String(length=36), nullable=False),
        sa.Column("nombre", sa.String(length=200), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("meta", sa.Text(), nullable=False),
        sa.Column("responsable", sa.String(length=120), nullable=False),
        sa.Column("fecha_inicio", sa.Date(), nullable=True),
        sa.Column("fecha_fin", sa.Date(), nullable=True),
        sa.Column("presupuesto_clp", sa.Integer(), nullable=False),
        sa.Column("requiere_evidencia", sa.Boolean(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_pme_accion_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_pme_accion_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["estandar_seleccionado_id"],
            ["pme_estandar_seleccionado.id"],
            name=op.f(
                "fk_pme_accion_estandar_seleccionado_id_pme_estandar_seleccionado"
            ),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pme_accion")),
    )
    op.create_index(
        op.f("ix_pme_accion_anio_escolar_id"),
        "pme_accion",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_pme_accion_establecimiento_id"),
        "pme_accion",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_pme_accion_estandar_seleccionado_id"),
        "pme_accion",
        ["estandar_seleccionado_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_pme_accion_estandar_seleccionado_id"), table_name="pme_accion"
    )
    op.drop_index(op.f("ix_pme_accion_establecimiento_id"), table_name="pme_accion")
    op.drop_index(op.f("ix_pme_accion_anio_escolar_id"), table_name="pme_accion")
    op.drop_table("pme_accion")
