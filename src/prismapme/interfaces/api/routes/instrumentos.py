"""Instrumentos de evaluación versionados (T3.2)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field

from prismapme.application import auditoria, instrumentos
from prismapme.domain.talleres.instrumentos import (
    CriterioDefinicion,
    EstadoVersion,
    NivelDefinicion,
    TipoInstrumento,
)
from prismapme.infrastructure.db.models import (
    CriterioInstrumento,
    Instrumento,
    InstrumentoVersion,
    NivelCriterio,
    Usuario,
)
from prismapme.infrastructure.db.unit_of_work import UnitOfWork
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["Instrumentos"])


class NivelEntrada(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    descripcion: str = Field(default="", max_length=1000)
    puntaje: int = Field(ge=0)


class CriterioEntrada(BaseModel):
    nombre: str = Field(min_length=2, max_length=200)
    descripcion: str = Field(default="", max_length=1000)
    puntaje_maximo: int = Field(ge=1, le=10000)
    niveles: list[NivelEntrada] = Field(default_factory=list)


class DefinicionEntrada(BaseModel):
    criterios: list[CriterioEntrada] = Field(default_factory=list)


class InstrumentoCrear(BaseModel):
    nombre: str = Field(min_length=2, max_length=200)
    tipo: TipoInstrumento
    descripcion: str = Field(default="", max_length=1000)


class InstrumentoActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=200)
    descripcion: str | None = Field(default=None, max_length=1000)


class VersionResumenSalida(BaseModel):
    id: str
    numero: int
    estado: EstadoVersion
    creado_en: datetime


class InstrumentoSalida(BaseModel):
    id: str
    taller_id: str
    anio_escolar_id: str
    nombre: str
    tipo: TipoInstrumento
    descripcion: str
    versiones: list[VersionResumenSalida]
    creado_en: datetime


class NivelSalida(BaseModel):
    id: str
    orden: int
    nombre: str
    descripcion: str
    puntaje: int


class CriterioSalida(BaseModel):
    id: str
    orden: int
    nombre: str
    descripcion: str
    puntaje_maximo: int
    niveles: list[NivelSalida]


class VersionDetalleSalida(BaseModel):
    id: str
    instrumento_id: str
    numero: int
    estado: EstadoVersion
    creado_en: datetime
    criterios: list[CriterioSalida]
    enviada_en: datetime | None = None
    enviada_por_id: str | None = None
    enviada_por_nombre: str | None = None
    revisada_en: datetime | None = None
    revisada_por_id: str | None = None
    revisada_por_nombre: str | None = None
    observaciones: str | None = None


class RevisionEntrada(BaseModel):
    resultado: Literal["OBSERVADO", "VALIDADO"]
    observaciones: str | None = Field(default=None, max_length=2000)


def _resumen_version(version: InstrumentoVersion) -> VersionResumenSalida:
    return VersionResumenSalida(
        id=version.id,
        numero=version.numero,
        estado=version.estado,
        creado_en=version.creado_en,
    )


def _salida_instrumento(
    instrumento: Instrumento, versiones: list[InstrumentoVersion]
) -> InstrumentoSalida:
    return InstrumentoSalida(
        id=instrumento.id,
        taller_id=instrumento.taller_id,
        anio_escolar_id=instrumento.anio_escolar_id,
        nombre=instrumento.nombre,
        tipo=instrumento.tipo,
        descripcion=instrumento.descripcion,
        versiones=[_resumen_version(version) for version in versiones],
        creado_en=instrumento.creado_en,
    )


def _nombre_usuario(uow: UnitOfWork, usuario_id: str | None) -> str | None:
    if usuario_id is None:
        return None
    usuario = uow.requiere_sesion().get(Usuario, usuario_id)
    return usuario.nombre if usuario is not None else None


def _salida_version(
    uow: UnitOfWork,
    version: InstrumentoVersion,
    criterios: list[tuple[CriterioInstrumento, list[NivelCriterio]]],
) -> VersionDetalleSalida:
    return VersionDetalleSalida(
        id=version.id,
        instrumento_id=version.instrumento_id,
        numero=version.numero,
        estado=version.estado,
        creado_en=version.creado_en,
        criterios=[
            CriterioSalida(
                id=criterio.id,
                orden=criterio.orden,
                nombre=criterio.nombre,
                descripcion=criterio.descripcion,
                puntaje_maximo=criterio.puntaje_maximo,
                niveles=[
                    NivelSalida(
                        id=nivel.id,
                        orden=nivel.orden,
                        nombre=nivel.nombre,
                        descripcion=nivel.descripcion,
                        puntaje=nivel.puntaje,
                    )
                    for nivel in niveles
                ],
            )
            for criterio, niveles in criterios
        ],
        enviada_en=version.enviada_en,
        enviada_por_id=version.enviada_por_id,
        enviada_por_nombre=_nombre_usuario(uow, version.enviada_por_id),
        revisada_en=version.revisada_en,
        revisada_por_id=version.revisada_por_id,
        revisada_por_nombre=_nombre_usuario(uow, version.revisada_por_id),
        observaciones=version.observaciones,
    )


@router.get(
    "/{establecimiento_id}/talleres/{taller_id}/instrumentos",
    response_model=list[InstrumentoSalida],
    summary="Listar instrumentos del taller",
    dependencies=[Depends(ExigirPermiso("talleres.leer"))],
)
def listar_instrumentos(
    establecimiento_id: str, taller_id: str, uow: UowDep
) -> list[InstrumentoSalida]:
    return [
        _salida_instrumento(instrumento, versiones)
        for instrumento, versiones in instrumentos.listar_instrumentos(
            uow, establecimiento_id=establecimiento_id, taller_id=taller_id
        )
    ]


@router.post(
    "/{establecimiento_id}/talleres/{taller_id}/instrumentos",
    response_model=InstrumentoSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear instrumento",
    description="Crea el instrumento con su versión 1 en BORRADOR.",
    dependencies=[Depends(ExigirPermiso("talleres.editar"))],
)
def crear_instrumento(
    establecimiento_id: str,
    taller_id: str,
    datos: InstrumentoCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> InstrumentoSalida:
    instrumento, version = instrumentos.crear_instrumento(
        uow,
        establecimiento_id=establecimiento_id,
        taller_id=taller_id,
        nombre=datos.nombre,
        tipo=datos.tipo,
        descripcion=datos.descripcion,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="instrumento.creado",
        entidad="instrumento",
        entidad_id=instrumento.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=instrumento.anio_escolar_id,
        detalle={"tipo": instrumento.tipo.value, "taller_id": taller_id},
    )
    return _salida_instrumento(instrumento, [version])


@router.patch(
    "/{establecimiento_id}/instrumentos/{instrumento_id}",
    response_model=InstrumentoSalida,
    summary="Actualizar nombre o descripción del instrumento",
    dependencies=[Depends(ExigirPermiso("talleres.editar"))],
)
def actualizar_instrumento(
    establecimiento_id: str,
    instrumento_id: str,
    datos: InstrumentoActualizar,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> InstrumentoSalida:
    cambios = datos.model_dump(exclude_unset=True)
    instrumento = instrumentos.actualizar_instrumento(
        uow,
        establecimiento_id=establecimiento_id,
        instrumento_id=instrumento_id,
        nombre=cambios.get("nombre"),
        descripcion=cambios.get("descripcion"),
    )
    versiones = instrumentos.versiones_de(
        uow, establecimiento_id=establecimiento_id, instrumento_id=instrumento.id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="instrumento.actualizado",
        entidad="instrumento",
        entidad_id=instrumento.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=instrumento.anio_escolar_id,
        detalle={"campos": sorted(cambios)},
    )
    return _salida_instrumento(instrumento, versiones)


@router.delete(
    "/{establecimiento_id}/instrumentos/{instrumento_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar instrumento",
    description="Solo si todas sus versiones están en BORRADOR.",
    dependencies=[Depends(ExigirPermiso("talleres.editar"))],
)
def eliminar_instrumento(
    establecimiento_id: str,
    instrumento_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    instrumento = instrumentos.eliminar_instrumento(
        uow, establecimiento_id=establecimiento_id, instrumento_id=instrumento_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="instrumento.eliminado",
        entidad="instrumento",
        entidad_id=instrumento.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=instrumento.anio_escolar_id,
        detalle={"nombre": instrumento.nombre},
    )


@router.post(
    "/{establecimiento_id}/instrumentos/{instrumento_id}/versiones",
    response_model=VersionDetalleSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear nueva versión",
    description="Copia los criterios y niveles de la última versión en una nueva BORRADOR.",
    dependencies=[Depends(ExigirPermiso("talleres.editar"))],
)
def crear_version(
    establecimiento_id: str,
    instrumento_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> VersionDetalleSalida:
    version = instrumentos.crear_version(
        uow, establecimiento_id=establecimiento_id, instrumento_id=instrumento_id
    )
    instrumento, version_detalle, criterios = instrumentos.detalle_version(
        uow,
        establecimiento_id=establecimiento_id,
        instrumento_id=instrumento_id,
        version_id=version.id,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="instrumento.version.creada",
        entidad="instrumento_version",
        entidad_id=version_detalle.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=instrumento.anio_escolar_id,
        detalle={"numero": version_detalle.numero},
    )
    return _salida_version(uow, version_detalle, criterios)


@router.get(
    "/{establecimiento_id}/instrumentos/{instrumento_id}/versiones/{version_id}",
    response_model=VersionDetalleSalida,
    summary="Ver definición de una versión",
    dependencies=[Depends(ExigirPermiso("talleres.leer"))],
)
def obtener_version(
    establecimiento_id: str,
    instrumento_id: str,
    version_id: str,
    uow: UowDep,
) -> VersionDetalleSalida:
    _, version, criterios = instrumentos.detalle_version(
        uow,
        establecimiento_id=establecimiento_id,
        instrumento_id=instrumento_id,
        version_id=version_id,
    )
    return _salida_version(uow, version, criterios)


@router.put(
    "/{establecimiento_id}/instrumentos/{instrumento_id}/versiones/{version_id}",
    response_model=VersionDetalleSalida,
    summary="Definir criterios y niveles de una versión",
    description=(
        "Reemplaza la definición. Solo permitido en BORRADOR: una versión que salió "
        "de borrador es inmutable. Las rúbricas exigen al menos dos niveles por criterio."
    ),
    dependencies=[Depends(ExigirPermiso("talleres.editar"))],
)
def definir_version(
    establecimiento_id: str,
    instrumento_id: str,
    version_id: str,
    datos: DefinicionEntrada,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> VersionDetalleSalida:
    criterios = [
        CriterioDefinicion(
            nombre=criterio.nombre,
            descripcion=criterio.descripcion,
            puntaje_maximo=criterio.puntaje_maximo,
            niveles=tuple(
                NivelDefinicion(
                    nombre=nivel.nombre,
                    descripcion=nivel.descripcion,
                    puntaje=nivel.puntaje,
                )
                for nivel in criterio.niveles
            ),
        )
        for criterio in datos.criterios
    ]
    version = instrumentos.definir_version(
        uow,
        establecimiento_id=establecimiento_id,
        instrumento_id=instrumento_id,
        version_id=version_id,
        criterios=criterios,
    )
    instrumento, version_detalle, guardados = instrumentos.detalle_version(
        uow,
        establecimiento_id=establecimiento_id,
        instrumento_id=instrumento_id,
        version_id=version.id,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="instrumento.version.definida",
        entidad="instrumento_version",
        entidad_id=version_detalle.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=instrumento.anio_escolar_id,
        detalle={"criterios": len(guardados)},
    )
    return _salida_version(uow, version_detalle, guardados)


@router.post(
    "/{establecimiento_id}/instrumentos/{instrumento_id}/versiones/{version_id}/enviar-revision",
    response_model=VersionDetalleSalida,
    summary="Enviar versión a revisión UTP",
    description="Transición BORRADOR → EN_REVISION. La versión debe tener criterios.",
    dependencies=[Depends(ExigirPermiso("talleres.editar"))],
)
def enviar_revision(
    establecimiento_id: str,
    instrumento_id: str,
    version_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> VersionDetalleSalida:
    version = instrumentos.enviar_a_revision(
        uow,
        establecimiento_id=establecimiento_id,
        instrumento_id=instrumento_id,
        version_id=version_id,
        usuario_id=usuario.id,
    )
    instrumento, version_detalle, criterios = instrumentos.detalle_version(
        uow,
        establecimiento_id=establecimiento_id,
        instrumento_id=instrumento_id,
        version_id=version.id,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="instrumento.version.enviada_revision",
        entidad="instrumento_version",
        entidad_id=version_detalle.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=instrumento.anio_escolar_id,
        detalle={"numero": version_detalle.numero},
    )
    return _salida_version(uow, version_detalle, criterios)


@router.post(
    "/{establecimiento_id}/instrumentos/{instrumento_id}/versiones/{version_id}/revisar",
    response_model=VersionDetalleSalida,
    summary="Revisar versión (UTP)",
    description=(
        "Transición EN_REVISION → OBSERVADO o VALIDADO. Observar exige "
        "observaciones; validar las admite opcionales. Registra quién y cuándo."
    ),
    dependencies=[Depends(ExigirPermiso("talleres.validar"))],
)
def revisar_version(
    establecimiento_id: str,
    instrumento_id: str,
    version_id: str,
    datos: RevisionEntrada,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> VersionDetalleSalida:
    version = instrumentos.revisar_version(
        uow,
        establecimiento_id=establecimiento_id,
        instrumento_id=instrumento_id,
        version_id=version_id,
        usuario_id=usuario.id,
        resultado=EstadoVersion(datos.resultado),
        observaciones=datos.observaciones,
    )
    instrumento, version_detalle, criterios = instrumentos.detalle_version(
        uow,
        establecimiento_id=establecimiento_id,
        instrumento_id=instrumento_id,
        version_id=version.id,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="instrumento.version.revisada",
        entidad="instrumento_version",
        entidad_id=version_detalle.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=instrumento.anio_escolar_id,
        detalle={"resultado": version_detalle.estado.value},
    )
    return _salida_version(uow, version_detalle, criterios)
