"""validacion utp de instrumentos

Revision ID: 0017_validacion_utp
Revises: 0016_instrumentos
Create Date: 2026-12-14

Trazabilidad del flujo de validación UTP (T3.3): quién envió a revisión, quién
revisó, cuándo y con qué observaciones.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0017_validacion_utp"
down_revision: str | None = "0016_instrumentos"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("instrumento_version") as batch:
        batch.add_column(sa.Column("enviada_en", db_types.FechaHoraUTC(), nullable=True))
        batch.add_column(sa.Column("enviada_por_id", sa.String(length=36), nullable=True))
        batch.add_column(sa.Column("revisada_en", db_types.FechaHoraUTC(), nullable=True))
        batch.add_column(sa.Column("revisada_por_id", sa.String(length=36), nullable=True))
        batch.add_column(sa.Column("observaciones", sa.Text(), nullable=True))
        batch.create_foreign_key(
            op.f("fk_instrumento_version_enviada_por_id_usuario"),
            "usuario",
            ["enviada_por_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch.create_foreign_key(
            op.f("fk_instrumento_version_revisada_por_id_usuario"),
            "usuario",
            ["revisada_por_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch.create_index(
            op.f("ix_instrumento_version_enviada_por_id"),
            ["enviada_por_id"],
            unique=False,
        )
        batch.create_index(
            op.f("ix_instrumento_version_revisada_por_id"),
            ["revisada_por_id"],
            unique=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("instrumento_version") as batch:
        batch.drop_index(op.f("ix_instrumento_version_revisada_por_id"))
        batch.drop_index(op.f("ix_instrumento_version_enviada_por_id"))
        batch.drop_constraint(
            op.f("fk_instrumento_version_revisada_por_id_usuario"), type_="foreignkey"
        )
        batch.drop_constraint(
            op.f("fk_instrumento_version_enviada_por_id_usuario"), type_="foreignkey"
        )
        batch.drop_column("observaciones")
        batch.drop_column("revisada_por_id")
        batch.drop_column("revisada_en")
        batch.drop_column("enviada_por_id")
        batch.drop_column("enviada_en")
