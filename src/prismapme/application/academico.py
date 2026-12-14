"""Nómina académica: cursos del año escolar (T2.0.1)."""

from __future__ import annotations

from sqlalchemy import select

from prismapme.domain.academico import normalizar_nivel, normalizar_nombre_curso
from prismapme.domain.nucleo.reglas import exigir_editable
from prismapme.errores import Conflicto, NoEncontrado
from prismapme.infrastructure.db.models import AnioEscolar, Curso
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork


def _cursos(uow: UnitOfWork, establecimiento_id: str) -> RepositorioBase[Curso]:
    return RepositorioBase(Curso, uow.requiere_sesion(), Alcance(establecimiento_id))


def _anio(uow: UnitOfWork, establecimiento_id: str, anio_id: str) -> AnioEscolar:
    anio = uow.requiere_sesion().scalars(
        select(AnioEscolar).where(
            AnioEscolar.id == anio_id,
            AnioEscolar.establecimiento_id == establecimiento_id,
        )
    ).first()
    if anio is None:
        raise NoEncontrado("El año escolar no existe en este establecimiento.")
    return anio


def _curso(uow: UnitOfWork, establecimiento_id: str, curso_id: str) -> Curso:
    curso = _cursos(uow, establecimiento_id).obtener(curso_id)
    if curso is None:
        raise NoEncontrado("El curso no existe en este establecimiento.")
    return curso


def _exigir_nombre_libre(
    uow: UnitOfWork,
    establecimiento_id: str,
    anio_escolar_id: str,
    nombre: str,
    *,
    excluir_id: str | None = None,
) -> None:
    repetidos = [
        curso
        for curso in _cursos(uow, establecimiento_id).filtrar(
            anio_escolar_id=anio_escolar_id, nombre=nombre
        )
        if curso.id != excluir_id
    ]
    if repetidos:
        raise Conflicto("Ya existe un curso con ese nombre en el año escolar.")


def crear(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    nombre: str,
    nivel: str | None = None,
) -> Curso:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    exigir_editable(anio.estado)

    nombre_limpio = normalizar_nombre_curso(nombre)
    _exigir_nombre_libre(uow, establecimiento_id, anio.id, nombre_limpio)

    return _cursos(uow, establecimiento_id).agregar(
        Curso(
            anio_escolar_id=anio.id,
            nombre=nombre_limpio,
            nivel=normalizar_nivel(nivel),
        )
    )


def listar(
    uow: UnitOfWork, *, establecimiento_id: str, anio_escolar_id: str | None = None
) -> list[Curso]:
    sentencia = _cursos(uow, establecimiento_id).consulta()
    if anio_escolar_id is not None:
        sentencia = sentencia.where(Curso.anio_escolar_id == anio_escolar_id)
    return list(uow.requiere_sesion().scalars(sentencia.order_by(Curso.nombre)))


def actualizar(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    curso_id: str,
    nombre: str | None = None,
    nivel: str | None = None,
) -> Curso:
    curso = _curso(uow, establecimiento_id, curso_id)
    anio = _anio(uow, establecimiento_id, curso.anio_escolar_id)
    exigir_editable(anio.estado)

    if nombre is not None:
        nombre_limpio = normalizar_nombre_curso(nombre)
        _exigir_nombre_libre(
            uow,
            establecimiento_id,
            curso.anio_escolar_id,
            nombre_limpio,
            excluir_id=curso.id,
        )
        curso.nombre = nombre_limpio

    if nivel is not None:
        curso.nivel = normalizar_nivel(nivel)

    uow.requiere_sesion().flush()
    return curso


def eliminar(
    uow: UnitOfWork, *, establecimiento_id: str, curso_id: str
) -> Curso:
    curso = _curso(uow, establecimiento_id, curso_id)
    anio = _anio(uow, establecimiento_id, curso.anio_escolar_id)
    exigir_editable(anio.estado)
    _cursos(uow, establecimiento_id).eliminar(curso)
    return curso
