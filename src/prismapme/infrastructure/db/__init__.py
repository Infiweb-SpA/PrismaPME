"""Capa de persistencia.

- ``base``          Base declarativa, convención de nombres y mixins.
- ``types``         UUIDv7 y fechas UTC portables (ADR-003, ADR-009).
- ``engine``        motor con pragmas de SQLite (WAL, claves foráneas).
- ``unit_of_work``  transacción por caso de uso y alcance (ADR-001, ADR-002).
- ``repository``    repositorio base con aislamiento obligatorio.
- ``models``        tablas del dominio.
"""

from prismapme.infrastructure.db.base import Base
from prismapme.infrastructure.db.engine import crear_fabrica_de_sesiones, crear_motor
from prismapme.infrastructure.db.repository import AlcanceRequeridoError, RepositorioBase
from prismapme.infrastructure.db.types import nuevo_id
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork

__all__ = [
    "Alcance",
    "AlcanceRequeridoError",
    "Base",
    "RepositorioBase",
    "UnitOfWork",
    "crear_fabrica_de_sesiones",
    "crear_motor",
    "nuevo_id",
]
