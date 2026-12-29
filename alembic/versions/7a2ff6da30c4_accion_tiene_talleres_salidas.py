"""accion tiene talleres/salidas (decision Si/No)

Revision ID: 7a2ff6da30c4
Revises: 0484bbd13df5
Create Date: 2026-12-29

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "7a2ff6da30c4"
down_revision: str | None = "0484bbd13df5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("pme_acciones", sa.Column("tiene_talleres_salidas", sa.Boolean(), nullable=True))


def downgrade() -> None:
    op.drop_column("pme_acciones", "tiene_talleres_salidas")
