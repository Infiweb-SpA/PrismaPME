"""permisos por establecimiento

Revision ID: d5ee70abe2e6
Revises: ea3a3ae81d70
Create Date: 2026-12-16 11:49:16.104297

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d5ee70abe2e6"
down_revision: str | None = "ea3a3ae81d70"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "rol_modulo_permisos_nueva",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("rol_id", sa.Integer(), nullable=False),
        sa.Column("establecimiento_id", sa.Integer(), nullable=False),
        sa.Column("modulo_id", sa.Integer(), nullable=False),
        sa.Column("nivel", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["establecimiento_id"], ["establecimientos.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["modulo_id"], ["modulos_sistema.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["rol_id"], ["roles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "rol_id",
            "establecimiento_id",
            "modulo_id",
            name="uq_rol_establecimiento_modulo",
        ),
    )
    op.execute(
        """
        INSERT INTO rol_modulo_permisos_nueva (rol_id, establecimiento_id, modulo_id, nivel)
        SELECT p.rol_id, e.id, p.modulo_id, p.nivel
        FROM rol_modulo_permisos p
        CROSS JOIN establecimientos e
        """
    )
    op.drop_table("rol_modulo_permisos")
    op.rename_table("rol_modulo_permisos_nueva", "rol_modulo_permisos")
    op.create_index(
        op.f("ix_rol_modulo_permisos_modulo_id"),
        "rol_modulo_permisos",
        ["modulo_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_rol_modulo_permisos_rol_id"),
        "rol_modulo_permisos",
        ["rol_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_rol_modulo_permisos_establecimiento_id"),
        "rol_modulo_permisos",
        ["establecimiento_id"],
        unique=False,
    )


def downgrade() -> None:
    op.create_table(
        "rol_modulo_permisos_vieja",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("rol_id", sa.Integer(), nullable=False),
        sa.Column("modulo_id", sa.Integer(), nullable=False),
        sa.Column("nivel", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["modulo_id"], ["modulos_sistema.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["rol_id"], ["roles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("rol_id", "modulo_id", name="uq_rol_modulo"),
    )
    op.execute(
        """
        INSERT INTO rol_modulo_permisos_vieja (rol_id, modulo_id, nivel)
        SELECT rol_id, modulo_id, MAX(nivel)
        FROM rol_modulo_permisos
        GROUP BY rol_id, modulo_id
        """
    )
    op.drop_table("rol_modulo_permisos")
    op.rename_table("rol_modulo_permisos_vieja", "rol_modulo_permisos")
    op.create_index(
        op.f("ix_rol_modulo_permisos_modulo_id"),
        "rol_modulo_permisos",
        ["modulo_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_rol_modulo_permisos_rol_id"),
        "rol_modulo_permisos",
        ["rol_id"],
        unique=False,
    )
