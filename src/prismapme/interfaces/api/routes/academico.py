"""Académico: cursos del año escolar (T2.0.1)."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict, Field

from prismapme.application import academico, auditoria
from prismapme.interfaces.api.dependencias import (
    ExigirPermiso,
    UowDep,
    UsuarioDep,
    contexto_de,
)

router = APIRouter(prefix="/establecimientos", tags=["académico"])


class CursoCrear(BaseModel):
    anio_escolar_id: str = Field(min_length=1)
    nombre: str = Field(min_length=2, max_length=80, examples=["1° Medio A"])
    nivel: str = Field(default="", max_length=40, examples=["1° Medio"])


class CursoActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=80)
    nivel: str | None = Field(default=None, max_length=40)


class CursoSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    anio_escolar_id: str
    nombre: str
    nivel: str
    creado_en: datetime


class EstudianteCrear(BaseModel):
    anio_escolar_id: str = Field(min_length=1)
    curso_id: str = Field(min_length=1)
    run: str = Field(min_length=3, max_length=12, examples=["12.345.678-5"])
    nombres: str = Field(min_length=2, max_length=120)
    apellidos: str = Field(min_length=2, max_length=120)


class EstudianteActualizar(BaseModel):
    run: str | None = Field(default=None, min_length=3, max_length=12)
    nombres: str | None = Field(default=None, min_length=2, max_length=120)
    apellidos: str | None = Field(default=None, min_length=2, max_length=120)
    curso_id: str | None = Field(default=None, min_length=1)


class EstudianteSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    anio_escolar_id: str
    curso_id: str
    run: str
    nombres: str
    apellidos: str
    creado_en: datetime


class ApoderadoCrear(BaseModel):
    run: str = Field(min_length=3, max_length=12, examples=["12.345.678-5"])
    nombres: str = Field(min_length=2, max_length=120)
    apellidos: str = Field(min_length=2, max_length=120)
    correo: str | None = Field(default=None, max_length=254)
    telefono: str | None = Field(default=None, max_length=30)


class ApoderadoActualizar(BaseModel):
    run: str | None = Field(default=None, min_length=3, max_length=12)
    nombres: str | None = Field(default=None, min_length=2, max_length=120)
    apellidos: str | None = Field(default=None, min_length=2, max_length=120)
    correo: str | None = Field(default=None, max_length=254)
    telefono: str | None = Field(default=None, max_length=30)


class ApoderadoSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    run: str
    nombres: str
    apellidos: str
    correo: str | None
    telefono: str | None
    creado_en: datetime


class VinculoCrear(BaseModel):
    apoderado_id: str = Field(min_length=1)
    parentesco: str = Field(min_length=2, max_length=40, examples=["Madre"])
    es_titular: bool = False


class ApoderadoDeEstudianteSalida(BaseModel):
    apoderado_id: str
    run: str
    nombres: str
    apellidos: str
    correo: str | None
    telefono: str | None
    parentesco: str
    es_titular: bool


@router.get(
    "/{establecimiento_id}/cursos",
    response_model=list[CursoSalida],
    summary="Listar cursos",
    dependencies=[Depends(ExigirPermiso("academico.leer"))],
)
def listar_cursos(
    establecimiento_id: str,
    uow: UowDep,
    anio_escolar_id: str | None = None,
) -> list[CursoSalida]:
    return [
        CursoSalida.model_validate(curso)
        for curso in academico.listar(
            uow,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
        )
    ]


@router.post(
    "/{establecimiento_id}/cursos",
    response_model=CursoSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear curso",
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def crear_curso(
    establecimiento_id: str,
    datos: CursoCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> CursoSalida:
    curso = academico.crear(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=datos.anio_escolar_id,
        nombre=datos.nombre,
        nivel=datos.nivel,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="curso.creado",
        entidad="curso",
        entidad_id=curso.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=curso.anio_escolar_id,
        detalle={"nombre": curso.nombre},
    )
    return CursoSalida.model_validate(curso)


@router.patch(
    "/{establecimiento_id}/cursos/{curso_id}",
    response_model=CursoSalida,
    summary="Actualizar curso",
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def actualizar_curso(
    establecimiento_id: str,
    curso_id: str,
    datos: CursoActualizar,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> CursoSalida:
    cambios = datos.model_dump(exclude_unset=True)
    curso = academico.actualizar(
        uow,
        establecimiento_id=establecimiento_id,
        curso_id=curso_id,
        nombre=cambios.get("nombre"),
        nivel=cambios.get("nivel"),
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="curso.actualizado",
        entidad="curso",
        entidad_id=curso.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=curso.anio_escolar_id,
        detalle={"campos": sorted(cambios)},
    )
    return CursoSalida.model_validate(curso)


@router.delete(
    "/{establecimiento_id}/cursos/{curso_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar curso",
    description="Solo en un año editable y sin estudiantes matriculados (T2.0.2).",
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def eliminar_curso(
    establecimiento_id: str,
    curso_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    curso = academico.eliminar(
        uow, establecimiento_id=establecimiento_id, curso_id=curso_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="curso.eliminado",
        entidad="curso",
        entidad_id=curso.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=curso.anio_escolar_id,
        detalle={"nombre": curso.nombre},
    )


@router.get(
    "/{establecimiento_id}/estudiantes",
    response_model=list[EstudianteSalida],
    summary="Listar estudiantes",
    description="Filtra por año y, opcionalmente, por curso.",
    dependencies=[Depends(ExigirPermiso("academico.leer"))],
)
def listar_estudiantes(
    establecimiento_id: str,
    uow: UowDep,
    anio_escolar_id: str | None = None,
    curso_id: str | None = None,
) -> list[EstudianteSalida]:
    return [
        EstudianteSalida.model_validate(estudiante)
        for estudiante in academico.listar_estudiantes(
            uow,
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
            curso_id=curso_id,
        )
    ]


@router.post(
    "/{establecimiento_id}/estudiantes",
    response_model=EstudianteSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear estudiante",
    description=(
        "Valida el RUN con módulo 11. El RUN es único dentro del año y el curso "
        "debe pertenecer al mismo año escolar."
    ),
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def crear_estudiante(
    establecimiento_id: str,
    datos: EstudianteCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> EstudianteSalida:
    estudiante = academico.crear_estudiante(
        uow,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=datos.anio_escolar_id,
        curso_id=datos.curso_id,
        run=datos.run,
        nombres=datos.nombres,
        apellidos=datos.apellidos,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="estudiante.creado",
        entidad="estudiante",
        entidad_id=estudiante.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=estudiante.anio_escolar_id,
        detalle={"curso_id": estudiante.curso_id},
    )
    return EstudianteSalida.model_validate(estudiante)


@router.patch(
    "/{establecimiento_id}/estudiantes/{estudiante_id}",
    response_model=EstudianteSalida,
    summary="Actualizar estudiante",
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def actualizar_estudiante(
    establecimiento_id: str,
    estudiante_id: str,
    datos: EstudianteActualizar,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> EstudianteSalida:
    cambios = datos.model_dump(exclude_unset=True)
    estudiante = academico.actualizar_estudiante(
        uow,
        establecimiento_id=establecimiento_id,
        estudiante_id=estudiante_id,
        run=cambios.get("run"),
        nombres=cambios.get("nombres"),
        apellidos=cambios.get("apellidos"),
        curso_id=cambios.get("curso_id"),
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="estudiante.actualizado",
        entidad="estudiante",
        entidad_id=estudiante.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=estudiante.anio_escolar_id,
        detalle={"campos": sorted(cambios)},
    )
    return EstudianteSalida.model_validate(estudiante)


@router.delete(
    "/{establecimiento_id}/estudiantes/{estudiante_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar estudiante",
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def eliminar_estudiante(
    establecimiento_id: str,
    estudiante_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    estudiante = academico.eliminar_estudiante(
        uow, establecimiento_id=establecimiento_id, estudiante_id=estudiante_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="estudiante.eliminado",
        entidad="estudiante",
        entidad_id=estudiante.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=estudiante.anio_escolar_id,
        detalle={"curso_id": estudiante.curso_id},
    )


@router.get(
    "/{establecimiento_id}/apoderados",
    response_model=list[ApoderadoSalida],
    summary="Listar apoderados",
    description="Búsqueda opcional por RUN, nombres o apellidos.",
    dependencies=[Depends(ExigirPermiso("academico.leer"))],
)
def listar_apoderados(
    establecimiento_id: str,
    uow: UowDep,
    buscar: str | None = None,
) -> list[ApoderadoSalida]:
    return [
        ApoderadoSalida.model_validate(apoderado)
        for apoderado in academico.listar_apoderados(
            uow, establecimiento_id=establecimiento_id, buscar=buscar
        )
    ]


@router.post(
    "/{establecimiento_id}/apoderados",
    response_model=ApoderadoSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear apoderado",
    description="Valida el RUN con módulo 11; es único dentro del establecimiento.",
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def crear_apoderado(
    establecimiento_id: str,
    datos: ApoderadoCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> ApoderadoSalida:
    apoderado = academico.crear_apoderado(
        uow,
        establecimiento_id=establecimiento_id,
        run=datos.run,
        nombres=datos.nombres,
        apellidos=datos.apellidos,
        correo=datos.correo,
        telefono=datos.telefono,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="apoderado.creado",
        entidad="apoderado",
        entidad_id=apoderado.id,
        establecimiento_id=establecimiento_id,
        detalle={"apellidos": apoderado.apellidos},
    )
    return ApoderadoSalida.model_validate(apoderado)


@router.patch(
    "/{establecimiento_id}/apoderados/{apoderado_id}",
    response_model=ApoderadoSalida,
    summary="Actualizar apoderado",
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def actualizar_apoderado(
    establecimiento_id: str,
    apoderado_id: str,
    datos: ApoderadoActualizar,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> ApoderadoSalida:
    cambios = datos.model_dump(exclude_unset=True)
    apoderado = academico.actualizar_apoderado(
        uow,
        establecimiento_id=establecimiento_id,
        apoderado_id=apoderado_id,
        run=cambios.get("run"),
        nombres=cambios.get("nombres"),
        apellidos=cambios.get("apellidos"),
        correo=cambios.get("correo"),
        telefono=cambios.get("telefono"),
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="apoderado.actualizado",
        entidad="apoderado",
        entidad_id=apoderado.id,
        establecimiento_id=establecimiento_id,
        detalle={"campos": sorted(cambios)},
    )
    return ApoderadoSalida.model_validate(apoderado)


@router.delete(
    "/{establecimiento_id}/apoderados/{apoderado_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar apoderado",
    description="Se rechaza con 409 si tiene estudiantes vinculados.",
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def eliminar_apoderado(
    establecimiento_id: str,
    apoderado_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    apoderado = academico.eliminar_apoderado(
        uow, establecimiento_id=establecimiento_id, apoderado_id=apoderado_id
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="apoderado.eliminado",
        entidad="apoderado",
        entidad_id=apoderado.id,
        establecimiento_id=establecimiento_id,
    )


@router.get(
    "/{establecimiento_id}/estudiantes/{estudiante_id}/apoderados",
    response_model=list[ApoderadoDeEstudianteSalida],
    summary="Listar apoderados de un estudiante",
    dependencies=[Depends(ExigirPermiso("academico.leer"))],
)
def listar_apoderados_de_estudiante(
    establecimiento_id: str, estudiante_id: str, uow: UowDep
) -> list[ApoderadoDeEstudianteSalida]:
    return [
        ApoderadoDeEstudianteSalida(
            apoderado_id=apoderado.id,
            run=apoderado.run,
            nombres=apoderado.nombres,
            apellidos=apoderado.apellidos,
            correo=apoderado.correo,
            telefono=apoderado.telefono,
            parentesco=vinculo.parentesco,
            es_titular=vinculo.es_titular,
        )
        for vinculo, apoderado in academico.listar_apoderados_de_estudiante(
            uow, establecimiento_id=establecimiento_id, estudiante_id=estudiante_id
        )
    ]


@router.post(
    "/{establecimiento_id}/estudiantes/{estudiante_id}/apoderados",
    response_model=ApoderadoDeEstudianteSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Vincular apoderado a un estudiante",
    description=(
        "Un apoderado se vincula una sola vez por estudiante. Marcar a uno como "
        "titular quita la titularidad de los demás del mismo estudiante."
    ),
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def vincular_apoderado(
    establecimiento_id: str,
    estudiante_id: str,
    datos: VinculoCrear,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> ApoderadoDeEstudianteSalida:
    vinculo = academico.vincular_estudiante(
        uow,
        establecimiento_id=establecimiento_id,
        estudiante_id=estudiante_id,
        apoderado_id=datos.apoderado_id,
        parentesco=datos.parentesco,
        es_titular=datos.es_titular,
    )
    apoderado = academico.listar_apoderados_de_estudiante(
        uow, establecimiento_id=establecimiento_id, estudiante_id=estudiante_id
    )
    actual = next(
        (par for par in apoderado if par[0].id == vinculo.id), None
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="vinculo.creado",
        entidad="estudiante_apoderado",
        entidad_id=vinculo.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=vinculo.anio_escolar_id,
        detalle={
            "estudiante_id": estudiante_id,
            "apoderado_id": datos.apoderado_id,
            "parentesco": vinculo.parentesco,
        },
    )
    assert actual is not None
    apoderado_actual = actual[1]
    return ApoderadoDeEstudianteSalida(
        apoderado_id=apoderado_actual.id,
        run=apoderado_actual.run,
        nombres=apoderado_actual.nombres,
        apellidos=apoderado_actual.apellidos,
        correo=apoderado_actual.correo,
        telefono=apoderado_actual.telefono,
        parentesco=vinculo.parentesco,
        es_titular=vinculo.es_titular,
    )


@router.delete(
    "/{establecimiento_id}/estudiantes/{estudiante_id}/apoderados/{apoderado_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desvincular apoderado de un estudiante",
    dependencies=[Depends(ExigirPermiso("academico.editar"))],
)
def desvincular_apoderado(
    establecimiento_id: str,
    estudiante_id: str,
    apoderado_id: str,
    uow: UowDep,
    usuario: UsuarioDep,
    request: Request,
) -> None:
    vinculo = academico.desvincular_estudiante(
        uow,
        establecimiento_id=establecimiento_id,
        estudiante_id=estudiante_id,
        apoderado_id=apoderado_id,
    )
    auditoria.registrar(
        uow,
        contexto=contexto_de(request, usuario),
        accion="vinculo.eliminado",
        entidad="estudiante_apoderado",
        entidad_id=vinculo.id,
        establecimiento_id=establecimiento_id,
        anio_escolar_id=vinculo.anio_escolar_id,
        detalle={"estudiante_id": estudiante_id, "apoderado_id": apoderado_id},
    )
