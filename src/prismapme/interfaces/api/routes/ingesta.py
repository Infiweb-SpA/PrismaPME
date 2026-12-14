"""Importador CSV/XLSX de Appoderado (T4.1)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile, status
from pydantic import BaseModel, ConfigDict, Field

from prismapme.application import auditoria, ingesta
from prismapme.infrastructure.db.models import PlantillaImportacion
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["Ingesta Appoderado"])

ArchivoSubido = Annotated[UploadFile, File()]
AnioEscolarForm = Annotated[str, Form()]
MapeoForm = Annotated[str, Form()]
PlantillaForm = Annotated[str | None, Form()]


class PlantillaCrear(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)
    descripcion: str = Field(default="", max_length=2000)
    mapeo: dict[str, str] = Field(
        examples=[{"run": "RUN", "asignatura": "Ramo", "nota": "Nota"}]
    )


class PlantillaActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=120)
    descripcion: str | None = Field(default=None, max_length=2000)
    mapeo: dict[str, str] | None = None


class PlantillaSalida(BaseModel):
    id: str
    nombre: str
    descripcion: str
    mapeo: dict[str, str]
    creado_en: datetime


class FilaPreviaSalida(BaseModel):
    numero: int
    run: str
    estudiante_id: str | None
    estudiante: str | None
    periodo: str
    asignatura: str
    nota: float | None
    asistencia: float | None
    anotacion: str | None
    valida: bool
    errores: list[str]


class PreviaSalida(BaseModel):
    columnas: list[str]
    total_filas: int
    validas: int
    invalidas: int
    filas: list[FilaPreviaSalida]


class ColumnasSalida(BaseModel):
    columnas: list[str]


class IngestaSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    anio_escolar_id: str
    plantilla_id: str | None
    nombre_archivo: str
    total_filas: int
    registros_creados: int
    creado_en: datetime


class RegistroSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    estudiante_id: str
    periodo: str
    asignatura: str
    nota: float | None
    asistencia: float | None
    anotacion: str | None
    creado_en: datetime


def _leer_archivo(archivo: UploadFile) -> tuple[str, bytes]:
    nombre = archivo.filename or "archivo"
    contenido = archivo.file.read()
    return nombre, contenido


def _salida_plantilla(plantilla: PlantillaImportacion) -> PlantillaSalida:
    return PlantillaSalida(
        id=plantilla.id,
        nombre=plantilla.nombre,
        descripcion=plantilla.descripcion,
        mapeo=ingesta.cargar_mapeo_publico(plantilla.mapeo),
        creado_en=plantilla.creado_en,
    )


def _salida_previa(vista: ingesta.VistaPrevia) -> PreviaSalida:
    return PreviaSalida(
        columnas=vista.columnas,
        total_filas=vista.total_filas,
        validas=vista.validas,
        invalidas=vista.invalidas,
        filas=[
            FilaPreviaSalida(
                numero=fila.numero,
                run=fila.run,
                estudiante_id=fila.estudiante_id,
                estudiante=fila.estudiante,
                periodo=fila.periodo,
                asignatura=fila.asignatura,
                nota=fila.nota,
                asistencia=fila.asistencia,
                anotacion=fila.anotacion,
                valida=fila.valida,
                errores=list(fila.errores),
            )
            for fila in vista.filas
        ],
    )


@router.get(
    "/{establecimiento_id}/plantillas-importacion",
    response_model=list[PlantillaSalida],
    summary="Listar plantillas de importación",
    dependencies=[Depends(ExigirPermiso("academico.leer"))],
)
def listar_plantillas(
    establecimiento_id: str, uow: UowDep
) -> list[PlantillaSalida]:
    return [
        _salida_plantilla(plantilla)
        for plantilla in ingesta.listar_plantillas(
            uow, establecimiento_id=establecimiento_id
        )
    ]


@router.post(
    "/{establecimiento_id}/plantillas-importacion",
    response_model=PlantillaSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear plantilla de importación",
    dependencies=[Depends(ExigirPermiso("academico.importar"))],
)
def crear_plantilla(
    establecimiento_id: str,
    datos: PlantillaCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> PlantillaSalida:
    plantilla = ingesta.crear_plantilla(
        uow,
        establecimiento_id=establecimiento_id,
        nombre=datos.nombre,
        descripcion=datos.descripcion,
        mapeo=datos.mapeo,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="plantilla_importacion.creada",
        entidad="plantilla_importacion",
        entidad_id=plantilla.id,
        establecimiento_id=establecimiento_id,
        detalle={"nombre": plantilla.nombre},
    )
    return _salida_plantilla(plantilla)


@router.patch(
    "/{establecimiento_id}/plantillas-importacion/{plantilla_id}",
    response_model=PlantillaSalida,
    summary="Actualizar plantilla de importación",
    dependencies=[Depends(ExigirPermiso("academico.importar"))],
)
def actualizar_plantilla(
    establecimiento_id: str,
    plantilla_id: str,
    datos: PlantillaActualizar,
    uow: UowDep,
) -> PlantillaSalida:
    cambios = datos.model_dump(exclude_unset=True)
    plantilla = ingesta.actualizar_plantilla(
        uow,
        establecimiento_id=establecimiento_id,
        plantilla_id=plantilla_id,
        nombre=cambios.get("nombre"),
        descripcion=cambios.get("descripcion"),
        mapeo=cambios.get("mapeo"),
    )
    return _salida_plantilla(plantilla)


@router.delete(
    "/{establecimiento_id}/plantillas-importacion/{plantilla_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar plantilla de importación",
    dependencies=[Depends(ExigirPermiso("academico.importar"))],
)
def eliminar_plantilla(
    establecimiento_id: str,
    plantilla_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    plantilla = ingesta.eliminar_plantilla(
        uow, establecimiento_id=establecimiento_id, plantilla_id=plantilla_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="plantilla_importacion.eliminada",
        entidad="plantilla_importacion",
        entidad_id=plantilla.id,
        establecimiento_id=establecimiento_id,
        detalle={"nombre": plantilla.nombre},
    )


@router.post(
    "/{establecimiento_id}/importaciones/columnas",
    response_model=ColumnasSalida,
    summary="Columnas detectadas en un archivo CSV/XLSX",
    dependencies=[Depends(ExigirPermiso("academico.importar"))],
)
def detectar_columnas(
    establecimiento_id: str, archivo: ArchivoSubido
) -> ColumnasSalida:
    nombre, contenido = _leer_archivo(archivo)
    return ColumnasSalida(columnas=ingesta.columnas_de_archivo(nombre, contenido))


@router.post(
    "/{establecimiento_id}/importaciones/previsualizar",
    response_model=PreviaSalida,
    summary="Previsualizar la importación sin guardar",
    description=(
        "Valida cada fila y devuelve los errores. No crea registros. El mapeo es "
        "un JSON campo_destino -> columna_origen."
    ),
    dependencies=[Depends(ExigirPermiso("academico.importar"))],
)
def previsualizar_importacion(
    establecimiento_id: str,
    uow: UowDep,
    anio_escolar_id: AnioEscolarForm,
    mapeo: MapeoForm,
    archivo: ArchivoSubido,
) -> PreviaSalida:
    nombre, contenido = _leer_archivo(archivo)
    vista = ingesta.previsualizar(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio_escolar_id,
        nombre_archivo=nombre,
        contenido=contenido,
        mapeo=mapeo,
    )
    return _salida_previa(vista)


@router.post(
    "/{establecimiento_id}/importaciones",
    response_model=IngestaSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Confirmar e importar el archivo",
    description="Solo guarda si todas las filas son válidas y el año está editable.",
    dependencies=[Depends(ExigirPermiso("academico.importar"))],
)
def confirmar_importacion(
    establecimiento_id: str,
    usuario: UsuarioDep,
    request: Request,
    uow: UowDep,
    anio_escolar_id: AnioEscolarForm,
    mapeo: MapeoForm,
    archivo: ArchivoSubido,
    plantilla_id: PlantillaForm = None,
) -> IngestaSalida:
    nombre, contenido = _leer_archivo(archivo)
    creada = ingesta.confirmar_importacion(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio_escolar_id,
        nombre_archivo=nombre,
        contenido=contenido,
        mapeo=mapeo,
        creada_por_id=usuario.id,
        plantilla_id=plantilla_id or None,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="ingesta.creada",
        entidad="ingesta_appoderado",
        entidad_id=creada.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=creada.anio_escolar_id,
        detalle={
            "nombre_archivo": creada.nombre_archivo,
            "total_filas": creada.total_filas,
            "registros_creados": creada.registros_creados,
            "plantilla_id": creada.plantilla_id,
        },
    )
    return IngestaSalida.model_validate(creada)


@router.get(
    "/{establecimiento_id}/ingestas",
    response_model=list[IngestaSalida],
    summary="Listar importaciones realizadas",
    dependencies=[Depends(ExigirPermiso("academico.leer"))],
)
def listar_ingestas(
    establecimiento_id: str,
    uow: UowDep,
    anio_escolar_id: str | None = None,
) -> list[IngestaSalida]:
    return [
        IngestaSalida.model_validate(registro)
        for registro in ingesta.listar_ingestas(
            uow, establecimiento_id=establecimiento_id, anio_escolar_id=anio_escolar_id
        )
    ]


@router.get(
    "/{establecimiento_id}/registros-academicos",
    response_model=list[RegistroSalida],
    summary="Listar registros académicos importados",
    dependencies=[Depends(ExigirPermiso("academico.leer"))],
)
def listar_registros(
    establecimiento_id: str,
    anio_escolar_id: str,
    uow: UowDep,
    estudiante_id: str | None = None,
) -> list[RegistroSalida]:
    return [
        RegistroSalida.model_validate(registro)
        for registro in ingesta.listar_registros(
            uow,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
            estudiante_id=estudiante_id,
        )
    ]
