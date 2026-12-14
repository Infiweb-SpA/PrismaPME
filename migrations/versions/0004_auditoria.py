"""auditoria

Revision ID: 0004_auditoria
Revises: 0003_roles_y_permisos
Create Date: 2026-12-14

Registro append-only. Además de no existir `actualizado_en`, la migración crea
disparadores que abortan UPDATE y DELETE: la inmutabilidad no depende del código.

Nota: los disparadores son de SQLite. Si algún día se migrara el motor (no está
previsto, ADR-010), habría que reimplementarlos como función + trigger.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db import types as db_types

revision: str = "0004_auditoria"
down_revision: str | None = "0003_roles_y_permisos"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DISPARADOR_UPDATE = """
CREATE TRIGGER audit_logs_sin_update
BEFORE UPDATE ON audit_logs
BEGIN
    SELECT RAISE(ABORT, 'audit_logs es append-only');
END
"""

DISPARADOR_DELETE = """
CREATE TRIGGER audit_logs_sin_delete
BEFORE DELETE ON audit_logs
BEGIN
    SELECT RAISE(ABORT, 'audit_logs es append-only');
END
"""


def upgrade() -> None:
    op.create_table(
        "audit_logs",
        sa.Column("usuario_id", sa.String(length=36), nullable=True),
        sa.Column("establecimiento_id", sa.String(length=36), nullable=True),
        sa.Column("anio_escolar_id", sa.String(length=36), nullable=True),
        sa.Column("accion", sa.String(length=60), nullable=False),
        sa.Column("entidad", sa.String(length=60), nullable=False),
        sa.Column("entidad_id", sa.String(length=36), nullable=True),
        sa.Column("detalle", sa.Text(), nullable=False),
        sa.Column("ip", sa.String(length=45), nullable=True),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column("creado_en", db_types.FechaHoraUTC(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(
            ["establecimiento_id"],
            ["establecimiento.id"],
            name=op.f("fk_audit_logs_establecimiento_id_establecimiento"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuario.id"],
            name=op.f("fk_audit_logs_usuario_id_usuario"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_logs")),
    )
    op.create_index(op.f("ix_audit_logs_accion"), "audit_logs", ["accion"], unique=False)
    op.create_index(
        op.f("ix_audit_logs_creado_en"), "audit_logs", ["creado_en"], unique=False
    )
    op.create_index(
        op.f("ix_audit_logs_establecimiento_id"),
        "audit_logs",
        ["establecimiento_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_audit_logs_usuario_id"), "audit_logs", ["usuario_id"], unique=False
    )

    op.execute(DISPARADOR_UPDATE)
    op.execute(DISPARADOR_DELETE)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS audit_logs_sin_delete")
    op.execute("DROP TRIGGER IF EXISTS audit_logs_sin_update")

    op.drop_index(op.f("ix_audit_logs_usuario_id"), table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_establecimiento_id"), table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_creado_en"), table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_accion"), table_name="audit_logs")
    op.drop_table("audit_logs")
