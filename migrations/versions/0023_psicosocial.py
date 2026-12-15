"""derivaciones y seguimiento psicosocial

Revision ID: 0023_psicosocial
Revises: 0022_alertas
Create Date: 2026-12-15

Tablas separadas de la nómina general para derivaciones, ficha clínica y
seguimientos psicosociales, con textos clínicos cifrados en reposo (T5.2,
ADR-008).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0023_psicosocial"
down_revision: str | None = "0022_alertas"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "derivacion_psicosocial",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("estudiante_id", sa.String(length=36), nullable=False),
        sa.Column("creada_por_id", sa.String(length=36), nullable=True),
        sa.Column("motivo", sa.Text(), nullable=False),
        sa.Column(
            "estado",
            sa.Enum(
                "PENDIENTE",
                "EN_SEGUIMIENTO",
                "CERRADA",
                name="estado_derivacion",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_derivacion_psicosocial_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["creada_por_id"],
            ["usuario.id"],
            name=op.f("fk_derivacion_psicosocial_creada_por_id_usuario"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f(
                "fk_derivacion_psicosocial_establecimiento_id_establecimiento"
            ),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["estudiante_id"],
            ["estudiante.id"],
            name=op.f("fk_derivacion_psicosocial_estudiante_id_estudiante"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_derivacion_psicosocial")),
    )
    op.create_index(
        op.f("ix_derivacion_psicosocial_anio_escolar_id"),
        "derivacion_psicosocial",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_derivacion_psicosocial_establecimiento_id"),
        "derivacion_psicosocial",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_derivacion_psicosocial_estudiante_id"),
        "derivacion_psicosocial",
        ["estudiante_id"],
        unique=False,
    )

    op.create_table(
        "ficha_psicosocial",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("derivacion_id", sa.String(length=36), nullable=False),
        sa.Column("antecedentes", sa.Text(), nullable=False),
        sa.Column("observaciones", sa.Text(), nullable=False),
        sa.Column("plan_intervencion", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_ficha_psicosocial_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["derivacion_id"],
            ["derivacion_psicosocial.id"],
            name=op.f("fk_ficha_psicosocial_derivacion_id_derivacion_psicosocial"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_ficha_psicosocial_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ficha_psicosocial")),
        sa.UniqueConstraint(
            "derivacion_id", name=op.f("uq_ficha_psicosocial_derivacion_id")
        ),
    )
    op.create_index(
        op.f("ix_ficha_psicosocial_anio_escolar_id"),
        "ficha_psicosocial",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_ficha_psicosocial_derivacion_id"),
        "ficha_psicosocial",
        ["derivacion_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_ficha_psicosocial_establecimiento_id"),
        "ficha_psicosocial",
        ["establecimiento_id"],
        unique=False,
    )

    op.create_table(
        "seguimiento_psicosocial",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("derivacion_id", sa.String(length=36), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("creada_por_id", sa.String(length=36), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_seguimiento_psicosocial_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["creada_por_id"],
            ["usuario.id"],
            name=op.f("fk_seguimiento_psicosocial_creada_por_id_usuario"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["derivacion_id"],
            ["derivacion_psicosocial.id"],
            name=op.f(
                "fk_seguimiento_psicosocial_derivacion_id_derivacion_psicosocial"
            ),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_seguimiento_psicosocial_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_seguimiento_psicosocial")),
    )
    op.create_index(
        op.f("ix_seguimiento_psicosocial_anio_escolar_id"),
        "seguimiento_psicosocial",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_seguimiento_psicosocial_derivacion_id"),
        "seguimiento_psicosocial",
        ["derivacion_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_seguimiento_psicosocial_establecimiento_id"),
        "seguimiento_psicosocial",
        ["establecimiento_id"],
        unique=False,
    )


def downgrade() -> None:
    for indice in (
        "ix_seguimiento_psicosocial_establecimiento_id",
        "ix_seguimiento_psicosocial_derivacion_id",
        "ix_seguimiento_psicosocial_anio_escolar_id",
    ):
        op.drop_index(op.f(indice), table_name="seguimiento_psicosocial")
    op.drop_table("seguimiento_psicosocial")

    for indice in (
        "ix_ficha_psicosocial_establecimiento_id",
        "ix_ficha_psicosocial_derivacion_id",
        "ix_ficha_psicosocial_anio_escolar_id",
    ):
        op.drop_index(op.f(indice), table_name="ficha_psicosocial")
    op.drop_table("ficha_psicosocial")

    for indice in (
        "ix_derivacion_psicosocial_estudiante_id",
        "ix_derivacion_psicosocial_establecimiento_id",
        "ix_derivacion_psicosocial_anio_escolar_id",
    ):
        op.drop_index(op.f(indice), table_name="derivacion_psicosocial")
    op.drop_table("derivacion_psicosocial")
