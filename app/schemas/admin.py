from pydantic import BaseModel


class EstablecimientoForm(BaseModel):
    rbd: str
    rut_base: str | None = None
    nombre: str
    sostenedor: str | None = None
    estado: str = "ACTIVO"


class AnioEscolarForm(BaseModel):
    establecimiento_id: int
    anio: int
    estado: str = "PLANIFICACION"
    duracion_ciclo_pme: int = 4


class RolForm(BaseModel):
    nombre: str
    descripcion: str | None = None
    es_super_admin: bool = False
    es_predefinido: bool = False
    activo: bool = True


class UsuarioForm(BaseModel):
    email: str
    nombre: str
    password: str | None = None
    activo: bool = True


class AsignacionForm(BaseModel):
    usuario_id: int
    establecimiento_id: int
    rol_id: int


class PermisoMatrizForm(BaseModel):
    rol_id: int
    niveles: dict[int, int]  # modulo_id -> nivel
