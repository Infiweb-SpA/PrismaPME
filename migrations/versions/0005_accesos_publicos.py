"""accesos publicos

Revision ID: 0005_accesos_publicos
Revises: 0004_auditoria
Create Date: 2026-12-14

Sesiones reutilizables con token temporal (F1.6) y sus registros. El token en
claro nunca se guarda: solo su SHA-256.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0005_accesos_publicos"
down_revision: str | None = "0004_auditoria"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "sesion_publica",
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=False),
        sa.Column(
            "tipo",
            sa.Enum(
                "SALIDA",
                "REUNION",
                "ENTREVISTA",
                name="tipo_acceso",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("titulo", sa.String(length=200), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("creada_por_id", sa.String(length=36), nullable=False),
        sa.Column("expira_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("cerrada_en", db_types.FechaHoraUTC(), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["creada_por_id"],
            ["usuario.id"],
            name=op.f("fk_sesion_publica_creada_por_id_usuario"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_sesion_publica_establecimiento_id_establecimiento"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sesion_publica")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_sesion_publica_token_hash")),
    )
    op.create_index(
        op.f("ix_sesion_publica_anio_escolar_id"),
        "sesion_publica",
        ["anio_escolar_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_sesion_publica_establecimiento_id"),
        "sesion_publica",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_sesion_publica_expira_en"),
        "sesion_publica",
        ["expira_en"],
        unique=False,
    )

    op.create_table(
        "registro_publico",
        sa.Column("sesion_id", sa.String(length=36), nullable=False),
        sa.Column("run", sa.String(length=12), nullable=False),
        sa.Column("nombre", sa.String(length=200), nullable=False),
        sa.Column("ip", sa.String(length=45), nullable=True),
        sa.Column("user_agent", sa.String(length=300), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(
            ["sesion_id"],
            ["sesion_publica.id"],
            name=op.f("fk_registro_publico_sesion_id_sesion_publica"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_registro_publico")),
        sa.UniqueConstraint("sesion_id", "run", name=op.f("uq_registro_publico_sesion_id")),
    )
    op.create_index(
        op.f("ix_registro_publico_sesion_id"),
        "registro_publico",
        ["sesion_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_registro_publico_sesion_id"), table_name="registro_publico"
    )
    op.drop_table("registro_publico")

    op.drop_index(
        op.f("ix_sesion_publica_expira_en"), table_name="sesion_publica"
    )
    op.drop_index(
        op.f("ix_sesion_publica_establecimiento_id"), table_name="sesion_publica"
    )
    op.drop_index(
        op.f("ix_sesion_publica_anio_escolar_id"), table_name="sesion_publica"
    )
    op.drop_table("sesion_publica")
