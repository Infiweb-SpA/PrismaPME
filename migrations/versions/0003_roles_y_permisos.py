"""roles y permisos

Revision ID: 0003_roles_y_permisos
Revises: 0002_usuarios_y_sesiones
Create Date: 2026-12-14

RBAC multi-establecimiento (F1.3). El catálogo de roles y permisos se siembra
con datos, no con la migración: `python -m prismapme.infrastructure.db.demo`.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0003_roles_y_permisos"
down_revision: str | None = "0002_usuarios_y_sesiones"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "permiso",
        sa.Column("codigo", sa.String(length=80), nullable=False),
        sa.Column("descripcion", sa.String(length=200), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_permiso")),
        sa.UniqueConstraint("codigo", name=op.f("uq_permiso_codigo")),
    )

    op.create_table(
        "rol",
        sa.Column("nombre", sa.String(length=40), nullable=False),
        sa.Column("descripcion", sa.String(length=200), nullable=False),
        sa.Column("es_sistema", sa.Boolean(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rol")),
        sa.UniqueConstraint("nombre", name=op.f("uq_rol_nombre")),
    )

    op.create_table(
        "rol_permiso",
        sa.Column("rol_id", sa.String(length=36), nullable=False),
        sa.Column("permiso_id", sa.String(length=36), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(
            ["permiso_id"],
            ["permiso.id"],
            name=op.f("fk_rol_permiso_permiso_id_permiso"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["rol_id"],
            ["rol.id"],
            name=op.f("fk_rol_permiso_rol_id_rol"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rol_permiso")),
        sa.UniqueConstraint("rol_id", "permiso_id", name=op.f("uq_rol_permiso_rol_id")),
    )
    op.create_index(
        op.f("ix_rol_permiso_permiso_id"), "rol_permiso", ["permiso_id"], unique=False
    )
    op.create_index(
        op.f("ix_rol_permiso_rol_id"), "rol_permiso", ["rol_id"], unique=False
    )

    op.create_table(
        "usuario_rol_establecimiento",
        sa.Column("usuario_id", sa.String(length=36), nullable=False),
        sa.Column("rol_id", sa.String(length=36), nullable=False),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("actualizado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_usuario_rol_establecimiento_establecimiento_id_establecimiento"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["rol_id"],
            ["rol.id"],
            name=op.f("fk_usuario_rol_establecimiento_rol_id_rol"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuario.id"],
            name=op.f("fk_usuario_rol_establecimiento_usuario_id_usuario"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_usuario_rol_establecimiento")),
        sa.UniqueConstraint(
            "usuario_id",
            "rol_id",
            "establecimiento_id",
            name=op.f("uq_usuario_rol_establecimiento_usuario_id"),
        ),
    )
    op.create_index(
        op.f("ix_usuario_rol_establecimiento_establecimiento_id"),
        "usuario_rol_establecimiento",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_usuario_rol_establecimiento_rol_id"),
        "usuario_rol_establecimiento",
        ["rol_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_usuario_rol_establecimiento_usuario_id"),
        "usuario_rol_establecimiento",
        ["usuario_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_usuario_rol_establecimiento_usuario_id"),
        table_name="usuario_rol_establecimiento",
    )
    op.drop_index(
        op.f("ix_usuario_rol_establecimiento_rol_id"),
        table_name="usuario_rol_establecimiento",
    )
    op.drop_index(
        op.f("ix_usuario_rol_establecimiento_establecimiento_id"),
        table_name="usuario_rol_establecimiento",
    )
    op.drop_table("usuario_rol_establecimiento")

    op.drop_index(op.f("ix_rol_permiso_rol_id"), table_name="rol_permiso")
    op.drop_index(op.f("ix_rol_permiso_permiso_id"), table_name="rol_permiso")
    op.drop_table("rol_permiso")

    op.drop_table("rol")
    op.drop_table("permiso")
