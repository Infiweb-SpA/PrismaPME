"""usuarios y sesiones

Revision ID: 0002_usuarios_y_sesiones
Revises: 0001_nucleo_inicial
Create Date: 2026-12-11

Usuarios con clave Argon2id y refresh tokens rotativos (ADR-004).
El token en claro nunca se guarda: solo su SHA-256.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0002_usuarios_y_sesiones"
down_revision: str | None = "0001_nucleo_inicial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "usuario",
        sa.Column("nombre", sa.String(length=200), nullable=False),
        sa.Column("correo", sa.String(length=254), nullable=False),
        sa.Column("hash_clave", sa.String(length=255), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.Column("intentos_fallidos", sa.Integer(), nullable=False),
        sa.Column("bloqueado_hasta", db_types.FechaHoraUTC(), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_usuario")),
        sa.UniqueConstraint("correo", name=op.f("uq_usuario_correo")),
    )

    op.create_table(
        "refresh_token",
        sa.Column("usuario_id", sa.String(length=36), nullable=False),
        sa.Column("hash_token", sa.String(length=64), nullable=False),
        sa.Column("expira_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("revocado_en", db_types.FechaHoraUTC(), nullable=True),
        sa.Column("reemplazado_por_id", sa.String(length=36), nullable=True),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["reemplazado_por_id"],
            ["refresh_token.id"],
            name=op.f("fk_refresh_token_reemplazado_por_id_refresh_token"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuario.id"],
            name=op.f("fk_refresh_token_usuario_id_usuario"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_refresh_token")),
        sa.UniqueConstraint("hash_token", name=op.f("uq_refresh_token_hash_token")),
    )
    op.create_index(
        op.f("ix_refresh_token_usuario_id"),
        "refresh_token",
        ["usuario_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_refresh_token_usuario_id"), table_name="refresh_token")
    op.drop_table("refresh_token")
    op.drop_table("usuario")
