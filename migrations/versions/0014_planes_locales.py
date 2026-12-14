"""planes locales y reuniones

Revision ID: 0014_planes_locales
Revises: 0013_acciones_pme
Create Date: 2026-12-14

Planes locales por año, reuniones de gestión con enlace opcional a una sesión
pública de asistencia (reutiliza F1.6/F1.7) y acuerdos de cada reunión (T2.4).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0014_planes_locales"
down_revision: str | None = "0013_acciones_pme"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "plan_local",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_plan_local_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_plan_local_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_plan_local")),
        sa.UniqueConstraint(
            "establecimiento_id",
            "anio_escolar_id",
            "nombre",
            name=op.f("uq_plan_local_establecimiento_id"),
        ),
    )
    op.create_index(
        op.f("ix_plan_local_anio_escolar_id"),
        "plan_local",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_plan_local_establecimiento_id"),
        "plan_local",
        ["establecimiento_id"],
        unique=False,
    )

    op.create_table(
        "reunion_gestion",
        sa.Column("plan_local_id", sa.String(length=36), nullable=False),
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("titulo", sa.String(length=200), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("sesion_publica_id", sa.String(length=36), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_reunion_gestion_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_reunion_gestion_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["plan_local_id"],
            ["plan_local.id"],
            name=op.f("fk_reunion_gestion_plan_local_id_plan_local"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["sesion_publica_id"],
            ["sesion_publica.id"],
            name=op.f("fk_reunion_gestion_sesion_publica_id_sesion_publica"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reunion_gestion")),
        sa.UniqueConstraint(
            "sesion_publica_id", name=op.f("uq_reunion_gestion_sesion_publica_id")
        ),
    )
    op.create_index(
        op.f("ix_reunion_gestion_anio_escolar_id"),
        "reunion_gestion",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_reunion_gestion_establecimiento_id"),
        "reunion_gestion",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_reunion_gestion_plan_local_id"),
        "reunion_gestion",
        ["plan_local_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_reunion_gestion_sesion_publica_id"),
        "reunion_gestion",
        ["sesion_publica_id"],
        unique=False,
    )

    op.create_table(
        "acuerdo_reunion",
        sa.Column("reunion_id", sa.String(length=36), nullable=False),
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("texto", sa.Text(), nullable=False),
        sa.Column("responsable", sa.String(length=120), nullable=True),
        sa.Column("fecha_compromiso", sa.Date(), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_acuerdo_reunion_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_acuerdo_reunion_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["reunion_id"],
            ["reunion_gestion.id"],
            name=op.f("fk_acuerdo_reunion_reunion_id_reunion_gestion"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_acuerdo_reunion")),
    )
    op.create_index(
        op.f("ix_acuerdo_reunion_anio_escolar_id"),
        "acuerdo_reunion",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_acuerdo_reunion_establecimiento_id"),
        "acuerdo_reunion",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_acuerdo_reunion_reunion_id"),
        "acuerdo_reunion",
        ["reunion_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_acuerdo_reunion_reunion_id"), table_name="acuerdo_reunion")
    op.drop_index(
        op.f("ix_acuerdo_reunion_establecimiento_id"), table_name="acuerdo_reunion"
    )
    op.drop_index(
        op.f("ix_acuerdo_reunion_anio_escolar_id"), table_name="acuerdo_reunion"
    )
    op.drop_table("acuerdo_reunion")

    op.drop_index(
        op.f("ix_reunion_gestion_sesion_publica_id"), table_name="reunion_gestion"
    )
    op.drop_index(
        op.f("ix_reunion_gestion_plan_local_id"), table_name="reunion_gestion"
    )
    op.drop_index(
        op.f("ix_reunion_gestion_establecimiento_id"), table_name="reunion_gestion"
    )
    op.drop_index(
        op.f("ix_reunion_gestion_anio_escolar_id"), table_name="reunion_gestion"
    )
    op.drop_table("reunion_gestion")

    op.drop_index(op.f("ix_plan_local_establecimiento_id"), table_name="plan_local")
    op.drop_index(op.f("ix_plan_local_anio_escolar_id"), table_name="plan_local")
    op.drop_table("plan_local")
