"""instrumentos versionados

Revision ID: 0016_instrumentos
Revises: 0015_talleres
Create Date: 2026-12-14

Instrumentos de evaluación por taller (`CHECKLIST` o `RUBRICA`) con versiones.
Cada versión nace en BORRADOR; los criterios y niveles cuelgan de la versión
(T3.2).
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0016_instrumentos"
down_revision: str | None = "0015_talleres"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "instrumento",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("taller_id", sa.String(length=36), nullable=False),
        sa.Column("nombre", sa.String(length=200), nullable=False),
        sa.Column(
            "tipo",
            sa.Enum(
                "CHECKLIST",
                "RUBRICA",
                name="tipo_instrumento",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_instrumento_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_instrumento_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["taller_id"],
            ["taller.id"],
            name=op.f("fk_instrumento_taller_id_taller"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_instrumento")),
    )
    op.create_index(
        op.f("ix_instrumento_anio_escolar_id"),
        "instrumento",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_instrumento_establecimiento_id"),
        "instrumento",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_instrumento_taller_id"), "instrumento", ["taller_id"], unique=False
    )

    op.create_table(
        "instrumento_version",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("instrumento_id", sa.String(length=36), nullable=False),
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column(
            "estado",
            sa.Enum(
                "BORRADOR",
                "EN_REVISION",
                "OBSERVADO",
                "VALIDADO",
                name="estado_version",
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
            name=op.f("fk_instrumento_version_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_instrumento_version_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["instrumento_id"],
            ["instrumento.id"],
            name=op.f("fk_instrumento_version_instrumento_id_instrumento"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_instrumento_version")),
        sa.UniqueConstraint(
            "instrumento_id",
            "numero",
            name=op.f("uq_instrumento_version_instrumento_id"),
        ),
    )
    op.create_index(
        op.f("ix_instrumento_version_anio_escolar_id"),
        "instrumento_version",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_instrumento_version_establecimiento_id"),
        "instrumento_version",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_instrumento_version_instrumento_id"),
        "instrumento_version",
        ["instrumento_id"],
        unique=False,
    )

    op.create_table(
        "criterio_instrumento",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("version_id", sa.String(length=36), nullable=False),
        sa.Column("orden", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(length=200), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("puntaje_maximo", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_criterio_instrumento_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_criterio_instrumento_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["version_id"],
            ["instrumento_version.id"],
            name=op.f("fk_criterio_instrumento_version_id_instrumento_version"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_criterio_instrumento")),
    )
    op.create_index(
        op.f("ix_criterio_instrumento_anio_escolar_id"),
        "criterio_instrumento",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_criterio_instrumento_establecimiento_id"),
        "criterio_instrumento",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_criterio_instrumento_version_id"),
        "criterio_instrumento",
        ["version_id"],
        unique=False,
    )

    op.create_table(
        "nivel_criterio",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column("criterio_id", sa.String(length=36), nullable=False),
        sa.Column("orden", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(length=80), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("puntaje", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(
            ["anio_escolar_id"],
            ["anio_escolar.id"],
            name=op.f("fk_nivel_criterio_anio_escolar_id_anio_escolar"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["criterio_id"],
            ["criterio_instrumento.id"],
            name=op.f("fk_nivel_criterio_criterio_id_criterio_instrumento"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_nivel_criterio_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_nivel_criterio")),
        sa.UniqueConstraint(
            "criterio_id", "orden", name=op.f("uq_nivel_criterio_criterio_id")
        ),
    )
    op.create_index(
        op.f("ix_nivel_criterio_anio_escolar_id"),
        "nivel_criterio",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_nivel_criterio_criterio_id"),
        "nivel_criterio",
        ["criterio_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_nivel_criterio_establecimiento_id"),
        "nivel_criterio",
        ["establecimiento_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_nivel_criterio_establecimiento_id"), table_name="nivel_criterio"
    )
    op.drop_index(op.f("ix_nivel_criterio_criterio_id"), table_name="nivel_criterio")
    op.drop_index(
        op.f("ix_nivel_criterio_anio_escolar_id"), table_name="nivel_criterio"
    )
    op.drop_table("nivel_criterio")

    op.drop_index(
        op.f("ix_criterio_instrumento_version_id"), table_name="criterio_instrumento"
    )
    op.drop_index(
        op.f("ix_criterio_instrumento_establecimiento_id"),
        table_name="criterio_instrumento",
    )
    op.drop_index(
        op.f("ix_criterio_instrumento_anio_escolar_id"),
        table_name="criterio_instrumento",
    )
    op.drop_table("criterio_instrumento")

    op.drop_index(
        op.f("ix_instrumento_version_instrumento_id"),
        table_name="instrumento_version",
    )
    op.drop_index(
        op.f("ix_instrumento_version_establecimiento_id"),
        table_name="instrumento_version",
    )
    op.drop_index(
        op.f("ix_instrumento_version_anio_escolar_id"),
        table_name="instrumento_version",
    )
    op.drop_table("instrumento_version")

    op.drop_index(op.f("ix_instrumento_taller_id"), table_name="instrumento")
    op.drop_index(op.f("ix_instrumento_establecimiento_id"), table_name="instrumento")
    op.drop_index(op.f("ix_instrumento_anio_escolar_id"), table_name="instrumento")
    op.drop_table("instrumento")
