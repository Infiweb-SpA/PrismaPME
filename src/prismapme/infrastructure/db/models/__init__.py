"""Modelos de persistencia.

Importar este paquete registra todas las tablas en ``Base.metadata``, que es lo
que Alembic usa para autogenerar migraciones.
"""

from prismapme.infrastructure.db.models.nucleo import (
    AnioEscolar,
    Establecimiento,
    EstadoAnioEscolar,
)

__all__ = ["AnioEscolar", "Establecimiento", "EstadoAnioEscolar"]
