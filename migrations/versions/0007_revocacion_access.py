"""revocacion de access tokens

Revision ID: 0007_revocacion_access
Revises: 0006_evidencia_firma
Create Date: 2026-12-14

Un access token JWT no se puede retirar por sí solo. Para que el logout sea
inmediato se agrega una denylist por `jti` y una marca de revocación masiva por
usuario (`sesiones_revocadas_en`): cualquier token emitido antes de esa marca
deja de servir.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0007_revocacion_access"
down_revision: str | None = "0006_evidencia_firma"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "usuario",
        sa.Column("sesiones_revocadas_en", db_types.FechaHoraUTC(), nullable=True),
    )

    op.create_table(
        "access_token_revocado",
        sa.Column("jti", sa.String(length=64), nullable=False),
        sa.Column("usuario_id", sa.String(length=36), nullable=False),
        sa.Column("expira_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuario.id"],
            name=op.f("fk_access_token_revocado_usuario_id_usuario"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_access_token_revocado")),
        sa.UniqueConstraint("jti", name=op.f("uq_access_token_revocado_jti")),
    )
    op.create_index(
        op.f("ix_access_token_revocado_creado_en"),
        "access_token_revocado",
        ["creado_en"],
        unique=False,
    )
    op.create_index(
        op.f("ix_access_token_revocado_expira_en"),
        "access_token_revocado",
        ["expira_en"],
        unique=False,
    )
    op.create_index(
        op.f("ix_access_token_revocado_usuario_id"),
        "access_token_revocado",
        ["usuario_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_access_token_revocado_usuario_id"),
        table_name="access_token_revocado",
    )
    op.drop_index(
        op.f("ix_access_token_revocado_expira_en"),
        table_name="access_token_revocado",
    )
    op.drop_index(
        op.f("ix_access_token_revocado_creado_en"),
        table_name="access_token_revocado",
    )
    op.drop_table("access_token_revocado")

    op.drop_column("usuario", "sesiones_revocadas_en")
