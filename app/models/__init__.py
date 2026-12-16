from app.models.auditoria import AuditoriaEvento  # noqa: F401
from app.models.core_auth import (  # noqa: F401
    AnioEscolar,
    Establecimiento,
    ModuloSistema,
    Rol,
    RolModuloPermiso,
    Usuario,
    UsuarioEstablecimientoRol,
)
from app.models.nomina import (  # noqa: F401
    Apoderado,
    Curso,
    Estudiante,
    EstudianteApoderado,
    LogImportacionAppoderado,
    Matricula,
)
from app.models.pme import (  # noqa: F401
    CatalogoBuenaPractica,
    CatalogoEstandar,
    DiaHito,
    PlanLocal,
    PmeAccion,
    PmeEstandarSeleccionado,
    ReunionPlanLocal,
    TallerSalida,
    pme_accion_buena_practica,
    pme_estandar_dia_hito,
)
