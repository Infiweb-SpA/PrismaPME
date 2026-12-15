"""Nómina académica: cursos del año escolar (T2.0.1)."""

from __future__ import annotations

from sqlalchemy import or_, select

from prismapme.domain.academico import (
    normalizar_nivel,
    normalizar_nombre_curso,
    normalizar_nombre_persona,
    normalizar_parentesco,
    normalizar_telefono_opcional,
)
from prismapme.domain.nucleo.reglas import exigir_editable
from prismapme.domain.nucleo.rut import normalizar_rut, validar_rut
from prismapme.domain.seguridad.politica import validar_correo
from prismapme.errores import Conflicto, DatosInvalidos, NoEncontrado
from prismapme.infrastructure.db.models import (
    Alerta,
    AnioEscolar,
    Apoderado,
    Curso,
    DerivacionPsicosocial,
    Estudiante,
    EstudianteApoderado,
    ResultadoDia,
)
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
    if _estudiantes(uow, establecimiento_id).filtrar(curso_id=curso.id):
        raise Conflicto(
            "El curso tiene estudiantes. Reasígnalos o elimínalos antes de borrarlo."
        )
    _cursos(uow, establecimiento_id).eliminar(curso)
    return curso


# --- estudiantes -----------------------------------------------------------


def _estudiantes(
    uow: UnitOfWork, establecimiento_id: str
) -> RepositorioBase[Estudiante]:
    return RepositorioBase(
        Estudiante, uow.requiere_sesion(), Alcance(establecimiento_id)
    )


def _estudiante(
    uow: UnitOfWork, establecimiento_id: str, estudiante_id: str
) -> Estudiante:
    estudiante = _estudiantes(uow, establecimiento_id).obtener(estudiante_id)
    if estudiante is None:
        raise NoEncontrado("El estudiante no existe en este establecimiento.")
    return estudiante


def _curso_del_anio(
    uow: UnitOfWork, establecimiento_id: str, curso_id: str, anio_escolar_id: str
) -> Curso:
    curso = _cursos(uow, establecimiento_id).obtener(curso_id)
    if curso is None or curso.anio_escolar_id != anio_escolar_id:
        raise NoEncontrado("El curso no existe en el año escolar seleccionado.")
    return curso


def _run_valido(run: str) -> str:
    if not validar_rut(run):
        raise DatosInvalidos("El RUN no es válido: revisa el dígito verificador.")
    return normalizar_rut(run)


def _exigir_run_libre(
    uow: UnitOfWork,
    establecimiento_id: str,
    anio_escolar_id: str,
    run: str,
    *,
    excluir_id: str | None = None,
) -> None:
    repetidos = [
        estudiante
        for estudiante in _estudiantes(uow, establecimiento_id).filtrar(
            anio_escolar_id=anio_escolar_id, run=run
        )
        if estudiante.id != excluir_id
    ]
    if repetidos:
        raise Conflicto("Ya existe un estudiante con ese RUN en el año escolar.")


def crear_estudiante(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    curso_id: str,
    run: str,
    nombres: str,
    apellidos: str,
) -> Estudiante:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    exigir_editable(anio.estado)
    _curso_del_anio(uow, establecimiento_id, curso_id, anio.id)

    run_normalizado = _run_valido(run)
    _exigir_run_libre(uow, establecimiento_id, anio.id, run_normalizado)

    return _estudiantes(uow, establecimiento_id).agregar(
        Estudiante(
            anio_escolar_id=anio.id,
            curso_id=curso_id,
            run=run_normalizado,
            nombres=normalizar_nombre_persona(nombres, campo="nombres"),
            apellidos=normalizar_nombre_persona(apellidos, campo="apellidos"),
        )
    )


def listar_estudiantes(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str | None = None,
    curso_id: str | None = None,
) -> list[Estudiante]:
    sentencia = _estudiantes(uow, establecimiento_id).consulta()
    if anio_escolar_id is not None:
        sentencia = sentencia.where(Estudiante.anio_escolar_id == anio_escolar_id)
    if curso_id is not None:
        sentencia = sentencia.where(Estudiante.curso_id == curso_id)
    return list(
        uow.requiere_sesion().scalars(
            sentencia.order_by(Estudiante.apellidos, Estudiante.nombres)
        )
    )


def actualizar_estudiante(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    estudiante_id: str,
    run: str | None = None,
    nombres: str | None = None,
    apellidos: str | None = None,
    curso_id: str | None = None,
) -> Estudiante:
    estudiante = _estudiante(uow, establecimiento_id, estudiante_id)
    anio = _anio(uow, establecimiento_id, estudiante.anio_escolar_id)
    exigir_editable(anio.estado)

    if curso_id is not None:
        _curso_del_anio(uow, establecimiento_id, curso_id, anio.id)
        estudiante.curso_id = curso_id

    if run is not None:
        run_normalizado = _run_valido(run)
        _exigir_run_libre(
            uow,
            establecimiento_id,
            estudiante.anio_escolar_id,
            run_normalizado,
            excluir_id=estudiante.id,
        )
        estudiante.run = run_normalizado

    if nombres is not None:
        estudiante.nombres = normalizar_nombre_persona(nombres, campo="nombres")
    if apellidos is not None:
        estudiante.apellidos = normalizar_nombre_persona(apellidos, campo="apellidos")

    uow.requiere_sesion().flush()
    return estudiante


def eliminar_estudiante(
    uow: UnitOfWork, *, establecimiento_id: str, estudiante_id: str
) -> Estudiante:
    estudiante = _estudiante(uow, establecimiento_id, estudiante_id)
    anio = _anio(uow, establecimiento_id, estudiante.anio_escolar_id)
    exigir_editable(anio.estado)
    tiene_dia = uow.requiere_sesion().scalars(
        select(ResultadoDia.id).where(ResultadoDia.estudiante_id == estudiante.id)
    ).first()
    if tiene_dia is not None:
        raise Conflicto(
            "El estudiante tiene resultados DIA. Elimínalos antes de borrarlo."
        )
    tiene_alertas = uow.requiere_sesion().scalars(
        select(Alerta.id).where(Alerta.estudiante_id == estudiante.id)
    ).first()
    if tiene_alertas is not None:
        raise Conflicto(
            "El estudiante tiene alertas generadas. Elimínalas antes de borrarlo."
        )
    tiene_derivacion = uow.requiere_sesion().scalars(
        select(DerivacionPsicosocial.id).where(
            DerivacionPsicosocial.estudiante_id == estudiante.id
        )
    ).first()
    if tiene_derivacion is not None:
        raise Conflicto(
            "El estudiante tiene registros asociados que impiden eliminarlo. "
            "Solicita apoyo al equipo responsable."
        )
    _estudiantes(uow, establecimiento_id).eliminar(estudiante)
    return estudiante


# --- apoderados y vínculos -------------------------------------------------


def _apoderados(
    uow: UnitOfWork, establecimiento_id: str
) -> RepositorioBase[Apoderado]:
    return RepositorioBase(
        Apoderado, uow.requiere_sesion(), Alcance(establecimiento_id)
    )


def _vinculos(
    uow: UnitOfWork, establecimiento_id: str
) -> RepositorioBase[EstudianteApoderado]:
    return RepositorioBase(
        EstudianteApoderado, uow.requiere_sesion(), Alcance(establecimiento_id)
    )


def _apoderado(
    uow: UnitOfWork, establecimiento_id: str, apoderado_id: str
) -> Apoderado:
    apoderado = _apoderados(uow, establecimiento_id).obtener(apoderado_id)
    if apoderado is None:
        raise NoEncontrado("El apoderado no existe en este establecimiento.")
    return apoderado


def _correo_opcional(correo: str | None) -> str | None:
    if correo is None or not correo.strip():
        return None
    return validar_correo(correo)


def _exigir_run_apoderado_libre(
    uow: UnitOfWork,
    establecimiento_id: str,
    run: str,
    *,
    excluir_id: str | None = None,
) -> None:
    repetidos = [
        apoderado
        for apoderado in _apoderados(uow, establecimiento_id).filtrar(run=run)
        if apoderado.id != excluir_id
    ]
    if repetidos:
        raise Conflicto("Ya existe un apoderado con ese RUN en el establecimiento.")


def crear_apoderado(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    run: str,
    nombres: str,
    apellidos: str,
    correo: str | None = None,
    telefono: str | None = None,
) -> Apoderado:
    run_normalizado = _run_valido(run)
    _exigir_run_apoderado_libre(uow, establecimiento_id, run_normalizado)

    return _apoderados(uow, establecimiento_id).agregar(
        Apoderado(
            run=run_normalizado,
            nombres=normalizar_nombre_persona(nombres, campo="nombres"),
            apellidos=normalizar_nombre_persona(apellidos, campo="apellidos"),
            correo=_correo_opcional(correo),
            telefono=normalizar_telefono_opcional(telefono),
        )
    )


def listar_apoderados(
    uow: UnitOfWork, *, establecimiento_id: str, buscar: str | None = None
) -> list[Apoderado]:
    sentencia = _apoderados(uow, establecimiento_id).consulta()
    if buscar and buscar.strip():
        patron = f"%{buscar.strip()}%"
        sentencia = sentencia.where(
            or_(
                Apoderado.run.ilike(patron),
                Apoderado.nombres.ilike(patron),
                Apoderado.apellidos.ilike(patron),
            )
        )
    return list(
        uow.requiere_sesion().scalars(
            sentencia.order_by(Apoderado.apellidos, Apoderado.nombres)
        )
    )


def actualizar_apoderado(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    apoderado_id: str,
    run: str | None = None,
    nombres: str | None = None,
    apellidos: str | None = None,
    correo: str | None = None,
    telefono: str | None = None,
) -> Apoderado:
    apoderado = _apoderado(uow, establecimiento_id, apoderado_id)

    if run is not None:
        run_normalizado = _run_valido(run)
        _exigir_run_apoderado_libre(
            uow, establecimiento_id, run_normalizado, excluir_id=apoderado.id
        )
        apoderado.run = run_normalizado

    if nombres is not None:
        apoderado.nombres = normalizar_nombre_persona(nombres, campo="nombres")
    if apellidos is not None:
        apoderado.apellidos = normalizar_nombre_persona(apellidos, campo="apellidos")
    if correo is not None:
        apoderado.correo = _correo_opcional(correo)
    if telefono is not None:
        apoderado.telefono = normalizar_telefono_opcional(telefono)

    uow.requiere_sesion().flush()
    return apoderado


def eliminar_apoderado(
    uow: UnitOfWork, *, establecimiento_id: str, apoderado_id: str
) -> Apoderado:
    apoderado = _apoderado(uow, establecimiento_id, apoderado_id)
    if _vinculos(uow, establecimiento_id).filtrar(apoderado_id=apoderado.id):
        raise Conflicto(
            "El apoderado tiene estudiantes vinculados. Desvincúlalos antes de eliminarlo."
        )
    _apoderados(uow, establecimiento_id).eliminar(apoderado)
    return apoderado


def vincular_estudiante(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    estudiante_id: str,
    apoderado_id: str,
    parentesco: str,
    es_titular: bool = False,
) -> EstudianteApoderado:
    estudiante = _estudiante(uow, establecimiento_id, estudiante_id)
    anio = _anio(uow, establecimiento_id, estudiante.anio_escolar_id)
    exigir_editable(anio.estado)
    apoderado = _apoderado(uow, establecimiento_id, apoderado_id)

    existentes = _vinculos(uow, establecimiento_id).filtrar(
        estudiante_id=estudiante.id
    )
    if any(vinculo.apoderado_id == apoderado.id for vinculo in existentes):
        raise Conflicto("Ese apoderado ya está vinculado al estudiante.")

    if es_titular:
        for vinculo in existentes:
            vinculo.es_titular = False

    return _vinculos(uow, establecimiento_id).agregar(
        EstudianteApoderado(
            anio_escolar_id=estudiante.anio_escolar_id,
            estudiante_id=estudiante.id,
            apoderado_id=apoderado.id,
            parentesco=normalizar_parentesco(parentesco),
            es_titular=es_titular,
        )
    )


def listar_apoderados_de_estudiante(
    uow: UnitOfWork, *, establecimiento_id: str, estudiante_id: str
) -> list[tuple[EstudianteApoderado, Apoderado]]:
    estudiante = _estudiante(uow, establecimiento_id, estudiante_id)
    sentencia = (
        select(EstudianteApoderado, Apoderado)
        .join(Apoderado, Apoderado.id == EstudianteApoderado.apoderado_id)
        .where(
            EstudianteApoderado.estudiante_id == estudiante.id,
            EstudianteApoderado.establecimiento_id == establecimiento_id,
        )
        .order_by(EstudianteApoderado.es_titular.desc(), Apoderado.apellidos)
    )
    filas = uow.requiere_sesion().execute(sentencia).all()
    return [(fila[0], fila[1]) for fila in filas]


def desvincular_estudiante(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    estudiante_id: str,
    apoderado_id: str,
) -> EstudianteApoderado:
    estudiante = _estudiante(uow, establecimiento_id, estudiante_id)
    anio = _anio(uow, establecimiento_id, estudiante.anio_escolar_id)
    exigir_editable(anio.estado)
    vinculo = next(
        (
            fila
            for fila in _vinculos(uow, establecimiento_id).filtrar(
                estudiante_id=estudiante.id, apoderado_id=apoderado_id
            )
        ),
        None,
    )
    if vinculo is None:
        raise NoEncontrado("El vínculo no existe.")
    _vinculos(uow, establecimiento_id).eliminar(vinculo)
    return vinculo
