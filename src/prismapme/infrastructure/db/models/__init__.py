"""Modelos de persistencia.

Importar este paquete registra todas las tablas en ``Base.metadata``, que es lo
que Alembic usa para autogenerar migraciones.
"""

from prismapme.infrastructure.db.models.academico import (
    Apoderado,
    Curso,
    Estudiante,
    EstudianteApoderado,
)
from prismapme.infrastructure.db.models.accesos import RegistroPublico, SesionPublica
from prismapme.infrastructure.db.models.auditoria import AuditLog
from prismapme.infrastructure.db.models.firmas import EvidenciaFirma
from prismapme.infrastructure.db.models.nucleo import (
    AnioEscolar,
    Establecimiento,
    EstadoAnioEscolar,
)
from prismapme.infrastructure.db.models.pme import (
    AccionPme,
    DimensionEstandar,
    EstandarIndicativo,
    PmeAnual,
    PmeEstandarSeleccionado,
    SubdimensionEstandar,
)
from prismapme.infrastructure.db.models.seguridad import (
    AccessTokenRevocado,
    Permiso,
    RefreshToken,
    Rol,
    RolPermiso,
    Usuario,
    UsuarioRolEstablecimiento,
)

__all__ = [
    "AccessTokenRevocado",
    "AccionPme",
    "AnioEscolar",
    "Apoderado",
    "AuditLog",
    "Curso",
    "DimensionEstandar",
    "Establecimiento",
    "EstadoAnioEscolar",
    "Estudiante",
    "EstudianteApoderado",
    "EstandarIndicativo",
    "EvidenciaFirma",
    "Permiso",
    "PmeAnual",
    "PmeEstandarSeleccionado",
    "RefreshToken",
    "RegistroPublico",
    "Rol",
    "RolPermiso",
    "SesionPublica",
    "SubdimensionEstandar",
    "Usuario",
    "UsuarioRolEstablecimiento",
]
