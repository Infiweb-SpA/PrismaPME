"""Modelos de persistencia.

Importar este paquete registra todas las tablas en ``Base.metadata``, que es lo
que Alembic usa para autogenerar migraciones.
"""

from prismapme.infrastructure.db.models.nucleo import (
    AnioEscolar,
    Establecimiento,
    EstadoAnioEscolar,
)
from prismapme.infrastructure.db.models.seguridad import RefreshToken, Usuario

__all__ = [
    "AnioEscolar",
    "Establecimiento",
    "EstadoAnioEscolar",
    "RefreshToken",
    "Usuario",
]
