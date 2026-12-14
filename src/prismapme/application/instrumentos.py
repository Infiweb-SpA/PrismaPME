"""Instrumentos de evaluación versionados (T3.2)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import delete, select

from prismapme.domain.nucleo.reglas import exigir_editable
from prismapme.domain.talleres.instrumentos import (
    CriterioDefinicion,
    EstadoVersion,
    TipoInstrumento,
    exigir_transicion,
    normalizar_definicion,
    normalizar_observaciones,
    validar_descripcion_instrumento,
    validar_nombre_instrumento,
)
from prismapme.errores import Conflicto, DatosInvalidos, NoEncontrado
from prismapme.infrastructure.db.models import (
    AnioEscolar,
    CriterioInstrumento,
    Instrumento,
    InstrumentoVersion,
    NivelCriterio,
    Taller,
)
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork


def _anio_editable(
    uow: UnitOfWork, establecimiento_id: str, anio_escolar_id: str
) -> AnioEscolar:
    anio = uow.requiere_sesion().scalars(
        select(AnioEscolar).where(
            AnioEscolar.id == anio_escolar_id,
            AnioEscolar.establecimiento_id == establecimiento_id,
        )
    ).first()
    if anio is None:
        raise NoEncontrado("El año escolar no existe en este establecimiento.")
    exigir_editable(anio.estado)
    return anio


def _instrumentos(
    uow: UnitOfWork, establecimiento_id: str
) -> RepositorioBase[Instrumento]:
    return RepositorioBase(
        Instrumento, uow.requiere_sesion(), Alcance(establecimiento_id)
    )


def _taller(uow: UnitOfWork, establecimiento_id: str, taller_id: str) -> Taller:
    taller = RepositorioBase(
        Taller, uow.requiere_sesion(), Alcance(establecimiento_id)
    ).obtener(taller_id)
    if taller is None:
        raise NoEncontrado("El taller no existe en este establecimiento.")
    return taller


def _instrumento(
    uow: UnitOfWork, establecimiento_id: str, instrumento_id: str
) -> Instrumento:
    instrumento = _instrumentos(uow, establecimiento_id).obtener(instrumento_id)
    if instrumento is None:
        raise NoEncontrado("El instrumento no existe en este establecimiento.")
    return instrumento


def _version(
    uow: UnitOfWork,
    establecimiento_id: str,
    instrumento_id: str,
    version_id: str,
) -> InstrumentoVersion:
    version = uow.requiere_sesion().scalars(
        select(InstrumentoVersion).where(
            InstrumentoVersion.id == version_id,
            InstrumentoVersion.instrumento_id == instrumento_id,
            InstrumentoVersion.establecimiento_id == establecimiento_id,
        )
    ).first()
    if version is None:
        raise NoEncontrado("La versión no existe en este instrumento.")
    return version


def crear_instrumento(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    taller_id: str,
    nombre: str,
    tipo: TipoInstrumento,
    descripcion: str = "",
) -> tuple[Instrumento, InstrumentoVersion]:
    taller = _taller(uow, establecimiento_id, taller_id)
    _anio_editable(uow, establecimiento_id, taller.anio_escolar_id)
    sesion = uow.requiere_sesion()

    instrumento = Instrumento(
        establecimiento_id=establecimiento_id,
        anio_escolar_id=taller.anio_escolar_id,
        taller_id=taller.id,
        nombre=validar_nombre_instrumento(nombre),
        tipo=tipo,
        descripcion=validar_descripcion_instrumento(descripcion),
    )
    sesion.add(instrumento)
    sesion.flush()

    version = InstrumentoVersion(
        establecimiento_id=establecimiento_id,
        anio_escolar_id=taller.anio_escolar_id,
        instrumento_id=instrumento.id,
        numero=1,
        estado=EstadoVersion.BORRADOR,
    )
    sesion.add(version)
    sesion.flush()
    return instrumento, version


def listar_instrumentos(
    uow: UnitOfWork, *, establecimiento_id: str, taller_id: str
) -> list[tuple[Instrumento, list[InstrumentoVersion]]]:
    taller = _taller(uow, establecimiento_id, taller_id)
    sesion = uow.requiere_sesion()
    instrumentos = list(
        sesion.scalars(
            select(Instrumento)
            .where(
                Instrumento.establecimiento_id == establecimiento_id,
                Instrumento.taller_id == taller.id,
            )
            .order_by(Instrumento.nombre)
        )
    )
    resultado: list[tuple[Instrumento, list[InstrumentoVersion]]] = []
    for instrumento in instrumentos:
        versiones = list(
            sesion.scalars(
                select(InstrumentoVersion)
                .where(InstrumentoVersion.instrumento_id == instrumento.id)
                .order_by(InstrumentoVersion.numero)
            )
        )
        resultado.append((instrumento, versiones))
    return resultado


def actualizar_instrumento(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    instrumento_id: str,
    nombre: str | None = None,
    descripcion: str | None = None,
) -> Instrumento:
    instrumento = _instrumento(uow, establecimiento_id, instrumento_id)
    _anio_editable(uow, establecimiento_id, instrumento.anio_escolar_id)
    if nombre is not None:
        instrumento.nombre = validar_nombre_instrumento(nombre)
    if descripcion is not None:
        instrumento.descripcion = validar_descripcion_instrumento(descripcion)
    uow.requiere_sesion().flush()
    return instrumento


def eliminar_instrumento(
    uow: UnitOfWork, *, establecimiento_id: str, instrumento_id: str
) -> Instrumento:
    instrumento = _instrumento(uow, establecimiento_id, instrumento_id)
    _anio_editable(uow, establecimiento_id, instrumento.anio_escolar_id)
    versiones = list(
        uow.requiere_sesion().scalars(
            select(InstrumentoVersion).where(
                InstrumentoVersion.instrumento_id == instrumento.id
            )
        )
    )
    if any(version.estado is not EstadoVersion.BORRADOR for version in versiones):
        raise Conflicto(
            "El instrumento tiene versiones en revisión o validadas; no se elimina."
        )
    uow.requiere_sesion().delete(instrumento)
    uow.requiere_sesion().flush()
    return instrumento


def _criterios_de(
    uow: UnitOfWork, version_id: str
) -> list[tuple[CriterioInstrumento, list[NivelCriterio]]]:
    sesion = uow.requiere_sesion()
    criterios = list(
        sesion.scalars(
            select(CriterioInstrumento)
            .where(CriterioInstrumento.version_id == version_id)
            .order_by(CriterioInstrumento.orden)
        )
    )
    resultado: list[tuple[CriterioInstrumento, list[NivelCriterio]]] = []
    for criterio in criterios:
        niveles = list(
            sesion.scalars(
                select(NivelCriterio)
                .where(NivelCriterio.criterio_id == criterio.id)
                .order_by(NivelCriterio.orden)
            )
        )
        resultado.append((criterio, niveles))
    return resultado


def versiones_de(
    uow: UnitOfWork, *, establecimiento_id: str, instrumento_id: str
) -> list[InstrumentoVersion]:
    instrumento = _instrumento(uow, establecimiento_id, instrumento_id)
    return list(
        uow.requiere_sesion().scalars(
            select(InstrumentoVersion)
            .where(InstrumentoVersion.instrumento_id == instrumento.id)
            .order_by(InstrumentoVersion.numero)
        )
    )


def detalle_version(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    instrumento_id: str,
    version_id: str,
) -> tuple[
    Instrumento,
    InstrumentoVersion,
    list[tuple[CriterioInstrumento, list[NivelCriterio]]],
]:
    instrumento = _instrumento(uow, establecimiento_id, instrumento_id)
    version = _version(uow, establecimiento_id, instrumento.id, version_id)
    return instrumento, version, _criterios_de(uow, version.id)


def crear_version(
    uow: UnitOfWork, *, establecimiento_id: str, instrumento_id: str
) -> InstrumentoVersion:
    instrumento = _instrumento(uow, establecimiento_id, instrumento_id)
    _anio_editable(uow, establecimiento_id, instrumento.anio_escolar_id)
    sesion = uow.requiere_sesion()

    versiones = list(
        sesion.scalars(
            select(InstrumentoVersion)
            .where(InstrumentoVersion.instrumento_id == instrumento.id)
            .order_by(InstrumentoVersion.numero.desc())
        )
    )
    ultima = versiones[0]
    nueva = InstrumentoVersion(
        establecimiento_id=establecimiento_id,
        anio_escolar_id=instrumento.anio_escolar_id,
        instrumento_id=instrumento.id,
        numero=ultima.numero + 1,
        estado=EstadoVersion.BORRADOR,
    )
    sesion.add(nueva)
    sesion.flush()

    for criterio, niveles in _criterios_de(uow, ultima.id):
        nuevo_criterio = CriterioInstrumento(
            establecimiento_id=establecimiento_id,
            anio_escolar_id=instrumento.anio_escolar_id,
            version_id=nueva.id,
            orden=criterio.orden,
            nombre=criterio.nombre,
            descripcion=criterio.descripcion,
            puntaje_maximo=criterio.puntaje_maximo,
        )
        sesion.add(nuevo_criterio)
        sesion.flush()
        for nivel in niveles:
            sesion.add(
                NivelCriterio(
                    establecimiento_id=establecimiento_id,
                    anio_escolar_id=instrumento.anio_escolar_id,
                    criterio_id=nuevo_criterio.id,
                    orden=nivel.orden,
                    nombre=nivel.nombre,
                    descripcion=nivel.descripcion,
                    puntaje=nivel.puntaje,
                )
            )
    sesion.flush()
    return nueva


def definir_version(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    instrumento_id: str,
    version_id: str,
    criterios: Sequence[CriterioDefinicion],
) -> InstrumentoVersion:
    instrumento = _instrumento(uow, establecimiento_id, instrumento_id)
    _anio_editable(uow, establecimiento_id, instrumento.anio_escolar_id)
    version = _version(uow, establecimiento_id, instrumento.id, version_id)

    if version.estado is not EstadoVersion.BORRADOR:
        raise Conflicto(
            "Solo se puede editar una versión en BORRADOR. Crea una nueva versión."
        )

    normalizados = normalizar_definicion(instrumento.tipo, criterios)
    sesion = uow.requiere_sesion()
    sesion.execute(
        delete(CriterioInstrumento).where(
            CriterioInstrumento.version_id == version.id
        )
    )
    sesion.flush()

    for orden_criterio, criterio in enumerate(normalizados, start=1):
        entidad = CriterioInstrumento(
            establecimiento_id=establecimiento_id,
            anio_escolar_id=instrumento.anio_escolar_id,
            version_id=version.id,
            orden=orden_criterio,
            nombre=criterio.nombre,
            descripcion=criterio.descripcion,
            puntaje_maximo=criterio.puntaje_maximo,
        )
        sesion.add(entidad)
        sesion.flush()
        for orden_nivel, nivel in enumerate(criterio.niveles, start=1):
            sesion.add(
                NivelCriterio(
                    establecimiento_id=establecimiento_id,
                    anio_escolar_id=instrumento.anio_escolar_id,
                    criterio_id=entidad.id,
                    orden=orden_nivel,
                    nombre=nivel.nombre,
                    descripcion=nivel.descripcion,
                    puntaje=nivel.puntaje,
                )
            )
    sesion.flush()
    return version


# --- flujo de validación UTP (T3.3) ---------------------------------------


def enviar_a_revision(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    instrumento_id: str,
    version_id: str,
    usuario_id: str,
) -> InstrumentoVersion:
    instrumento = _instrumento(uow, establecimiento_id, instrumento_id)
    _anio_editable(uow, establecimiento_id, instrumento.anio_escolar_id)
    version = _version(uow, establecimiento_id, instrumento.id, version_id)
    exigir_transicion(version.estado, EstadoVersion.EN_REVISION)

    if not _criterios_de(uow, version.id):
        raise Conflicto("La versión no tiene criterios definidos.")

    version.estado = EstadoVersion.EN_REVISION
    version.enviada_en = datetime.now(UTC)
    version.enviada_por_id = usuario_id
    uow.requiere_sesion().flush()
    return version


def revisar_version(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    instrumento_id: str,
    version_id: str,
    usuario_id: str,
    resultado: EstadoVersion,
    observaciones: str | None = None,
) -> InstrumentoVersion:
    if resultado not in (EstadoVersion.OBSERVADO, EstadoVersion.VALIDADO):
        raise DatosInvalidos(
            "El resultado de la revisión debe ser OBSERVADO o VALIDADO."
        )

    instrumento = _instrumento(uow, establecimiento_id, instrumento_id)
    _anio_editable(uow, establecimiento_id, instrumento.anio_escolar_id)
    version = _version(uow, establecimiento_id, instrumento.id, version_id)
    exigir_transicion(version.estado, resultado)

    limpio = normalizar_observaciones(
        observaciones, obligatorias=(resultado is EstadoVersion.OBSERVADO)
    )
    version.estado = resultado
    version.revisada_en = datetime.now(UTC)
    version.revisada_por_id = usuario_id
    version.observaciones = limpio
    uow.requiere_sesion().flush()
    return version
