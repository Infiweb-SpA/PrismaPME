"""taller publico objetivo (estudiantes/docentes/otros)

Revision ID: a6baec81ae77
Revises: 308eb0a4d6af
Create Date: 2026-12-29

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a6baec81ae77"
down_revision: str | None = "308eb0a4d6af"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("talleres_salidas", sa.Column("publico_objetivo", sa.String(length=30), nullable=True))
    # Backfill: talleres legados con curso se infieren dirigidos a estudiantes.
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "UPDATE talleres_salidas SET publico_objetivo = 'ESTUDIANTES' "
            "WHERE publico_objetivo IS NULL AND curso_id IS NOT NULL"
        )
    )


def downgrade() -> None:
    op.drop_column("talleres_salidas", "publico_objetivo")
