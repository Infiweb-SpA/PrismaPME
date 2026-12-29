"""DIA e Hitos: nombre del modulo y escala de cinco estados

Revision ID: 0484bbd13df5
Revises: 339202a05316
Create Date: 2026-12-29

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0484bbd13df5"
down_revision: str | None = "339202a05316"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    # Nombre visible del modulo (correccion "DIA y Hitos" -> "DIA e Hitos").
    bind.execute(sa.text("UPDATE modulos_sistema SET nombre_visible = 'DIA e Hitos' WHERE codigo = 'DIA_HITOS'"))
    # Escala legada a cinco estados: primero Logrado(4.0-4.7) -> Parcialmente logrado,
    # luego Cumplidor(5.5-7.0) -> Logrado; despues se agrega "No realizado" (0.0-0.0) por contexto.
    bind.execute(
        sa.text(
            "UPDATE escala_tramos_logro SET nombre = 'Parcialmente logrado' "
            "WHERE nombre = 'Logrado' AND nota_min = 4.0 AND nota_max = 4.7"
        )
    )
    bind.execute(sa.text("UPDATE escala_tramos_logro SET nombre = 'Logrado' WHERE nombre = 'Cumplidor'"))
    # Clasificaciones historicas: Logrado(legado) -> temporal -> Parcialmente logrado; Cumplidor -> Logrado.
    bind.execute(
        sa.text(
            "UPDATE dia_resultados_estudiante SET tramo_clasificacion = '__LEGADO_LOG__' "
            "WHERE tramo_clasificacion = 'Logrado'"
        )
    )
    bind.execute(
        sa.text(
            "UPDATE dia_resultados_estudiante SET tramo_clasificacion = 'Logrado' "
            "WHERE tramo_clasificacion = 'Cumplidor'"
        )
    )
    bind.execute(
        sa.text(
            "UPDATE dia_resultados_estudiante SET tramo_clasificacion = 'Parcialmente logrado' "
            "WHERE tramo_clasificacion = '__LEGADO_LOG__'"
        )
    )
    contextos = bind.execute(
        sa.text("SELECT DISTINCT establecimiento_id, anio_escolar_id FROM escala_tramos_logro")
    ).fetchall()
    for establecimiento_id, anio_escolar_id in contextos:
        existe = bind.execute(
            sa.text(
                "SELECT COUNT(*) FROM escala_tramos_logro WHERE establecimiento_id = :est "
                "AND anio_escolar_id = :anio AND nombre = 'No realizado'"
            ),
            {"est": establecimiento_id, "anio": anio_escolar_id},
        ).scalar()
        if not existe:
            bind.execute(
                sa.text(
                    "INSERT INTO escala_tramos_logro (establecimiento_id, anio_escolar_id, nombre, "
                    "nota_min, nota_max, orden, created_at) "
                    "VALUES (:est, :anio, 'No realizado', 0.0, 0.0, 5, CURRENT_TIMESTAMP)"
                ),
                {"est": establecimiento_id, "anio": anio_escolar_id},
            )


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text("DELETE FROM escala_tramos_logro WHERE nombre = 'No realizado'"))
    bind.execute(
        sa.text("UPDATE escala_tramos_logro SET nombre = 'Cumplidor' WHERE nombre = 'Logrado' AND nota_min = 5.5")
    )
    bind.execute(sa.text("UPDATE escala_tramos_logro SET nombre = 'Logrado' WHERE nombre = 'Parcialmente logrado'"))
    bind.execute(
        sa.text(
            "UPDATE dia_resultados_estudiante SET tramo_clasificacion = '__LEGADO_LOG__' "
            "WHERE tramo_clasificacion = 'Parcialmente logrado'"
        )
    )
    bind.execute(
        sa.text(
            "UPDATE dia_resultados_estudiante SET tramo_clasificacion = 'Cumplidor' "
            "WHERE tramo_clasificacion = 'Logrado'"
        )
    )
    bind.execute(
        sa.text(
            "UPDATE dia_resultados_estudiante SET tramo_clasificacion = 'Logrado' "
            "WHERE tramo_clasificacion = '__LEGADO_LOG__'"
        )
    )
    bind.execute(sa.text("UPDATE modulos_sistema SET nombre_visible = 'DIA y Hitos' WHERE codigo = 'DIA_HITOS'"))
