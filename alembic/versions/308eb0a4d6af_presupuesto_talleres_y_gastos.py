"""presupuesto en talleres, gastos y modulo PRESUPUESTO

Revision ID: 308eb0a4d6af
Revises: 7a2ff6da30c4
Create Date: 2026-12-29

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "308eb0a4d6af"
down_revision: str | None = "7a2ff6da30c4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("talleres_salidas", sa.Column("presupuesto_asignado", sa.Integer(), nullable=True))
    op.create_table(
        "talleres_gastos",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("taller_id", sa.Integer(), nullable=False),
        sa.Column("concepto", sa.String(length=200), nullable=False),
        sa.Column("monto", sa.Integer(), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["taller_id"], ["talleres_salidas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_talleres_gastos_taller_id"), "talleres_gastos", ["taller_id"], unique=False)
    op.create_table(
        "presupuestos_asignados",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("establecimiento_id", sa.Integer(), nullable=False),
        sa.Column("anio_escolar_id", sa.Integer(), nullable=False),
        sa.Column("monto_total", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["anio_escolar_id"], ["anios_escolares.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["establecimiento_id"], ["establecimientos.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("establecimiento_id", "anio_escolar_id", name="uq_presupuesto_contexto"),
    )
    op.create_index(
        op.f("ix_presupuestos_asignados_anio_escolar_id"), "presupuestos_asignados", ["anio_escolar_id"], unique=False
    )
    op.create_index(
        op.f("ix_presupuestos_asignados_establecimiento_id"),
        "presupuestos_asignados",
        ["establecimiento_id"],
        unique=False,
    )
    # Modulo transversal PRESUPUESTO + permisos por rol/establecimiento existentes.
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "INSERT INTO modulos_sistema (codigo, nombre_visible, ruta_base, orden, activo) "
            "SELECT 'PRESUPUESTO', 'Presupuesto y Gastos', '/', 7, 1 "
            "WHERE NOT EXISTS (SELECT 1 FROM modulos_sistema WHERE codigo = 'PRESUPUESTO')"
        )
    )
    bind.execute(
        sa.text(
            "INSERT INTO rol_modulo_permisos (rol_id, establecimiento_id, modulo_id, nivel) "
            "SELECT DISTINCT rmp.rol_id, rmp.establecimiento_id, "
            "(SELECT id FROM modulos_sistema WHERE codigo = 'PRESUPUESTO'), "
            "CASE (SELECT nombre FROM roles WHERE id = rmp.rol_id) "
            "WHEN 'Director / Equipo Directivo' THEN 2 "
            "WHEN 'Coordinador SEP' THEN 2 "
            "WHEN 'Sostenedor' THEN 1 "
            "WHEN 'UTP' THEN 1 "
            "ELSE 0 END "
            "FROM rol_modulo_permisos rmp "
            "WHERE NOT EXISTS ("
            "SELECT 1 FROM rol_modulo_permisos p "
            "WHERE p.rol_id = rmp.rol_id AND p.establecimiento_id = rmp.establecimiento_id "
            "AND p.modulo_id = (SELECT id FROM modulos_sistema WHERE codigo = 'PRESUPUESTO'))"
        )
    )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "DELETE FROM rol_modulo_permisos WHERE modulo_id = "
            "(SELECT id FROM modulos_sistema WHERE codigo = 'PRESUPUESTO')"
        )
    )
    bind.execute(sa.text("DELETE FROM modulos_sistema WHERE codigo = 'PRESUPUESTO'"))
    op.drop_table("presupuestos_asignados")
    op.drop_table("talleres_gastos")
    op.drop_column("talleres_salidas", "presupuesto_asignado")
