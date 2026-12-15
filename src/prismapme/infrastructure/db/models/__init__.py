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
from prismapme.infrastructure.db.models.alertas import Alerta, ReglaAlerta
from prismapme.infrastructure.db.models.auditoria import AuditLog
from prismapme.infrastructure.db.models.dia import (
    ResultadoDia,
    ResultadoDiaIndicador,
)
from prismapme.infrastructure.db.models.firmas import EvidenciaFirma
from prismapme.infrastructure.db.models.ingesta import (
    IngestaAppoderado,
    PlantillaImportacion,
    RegistroAcademico,
)
from prismapme.infrastructure.db.models.nucleo import (
    AnioEscolar,
    Establecimiento,
    EstadoAnioEscolar,
)
from prismapme.infrastructure.db.models.pme import (
    AccionPme,
    AcuerdoReunion,
    DimensionEstandar,
    EstandarIndicativo,
    PlanLocal,
    PmeAnual,
    PmeEstandarSeleccionado,
    ReunionGestion,
    SubdimensionEstandar,
)
from prismapme.infrastructure.db.models.psicosocial import (
    DerivacionPsicosocial,
    FichaPsicosocial,
    SeguimientoPsicosocial,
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
from prismapme.infrastructure.db.models.talleres import (
    CriterioInstrumento,
    Evaluacion,
    EvaluacionEstudiante,
    Instrumento,
    InstrumentoVersion,
    NivelCriterio,
    ResultadoCriterio,
    Taller,
)

__all__ = [
    "AccessTokenRevocado",
    "AccionPme",
    "AcuerdoReunion",
    "Alerta",
    "AnioEscolar",
    "Apoderado",
    "AuditLog",
    "CriterioInstrumento",
    "Curso",
    "DerivacionPsicosocial",
    "DimensionEstandar",
    "Establecimiento",
    "EstadoAnioEscolar",
    "Estudiante",
    "EstudianteApoderado",
    "EstandarIndicativo",
    "Evaluacion",
    "EvaluacionEstudiante",
    "EvidenciaFirma",
    "FichaPsicosocial",
    "Instrumento",
    "InstrumentoVersion",
    "IngestaAppoderado",
    "NivelCriterio",
    "Permiso",
    "PlanLocal",
    "PlantillaImportacion",
    "PmeAnual",
    "PmeEstandarSeleccionado",
    "RefreshToken",
    "ReglaAlerta",
    "RegistroAcademico",
    "RegistroPublico",
    "ResultadoCriterio",
    "ResultadoDia",
    "ResultadoDiaIndicador",
    "ReunionGestion",
    "Rol",
    "RolPermiso",
    "SeguimientoPsicosocial",
    "SesionPublica",
    "SubdimensionEstandar",
    "Taller",
    "Usuario",
    "UsuarioRolEstablecimiento",
]
