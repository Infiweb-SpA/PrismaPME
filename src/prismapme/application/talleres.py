"""Talleres y salidas pedagógicas vinculados a acciones PME (T3.1)."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select

from prismapme.application import accesos
from prismapme.domain.accesos import TipoAcceso
from prismapme.domain.nucleo.reglas import exigir_editable
from prismapme.domain.pme.reglas import normalizar_texto, validar_fechas
from prismapme.domain.talleres import TipoTaller
from prismapme.errores import Conflicto, DatosInvalidos, NoEncontrado
from prismapme.infrastructure.db.models import (
    AccionPme,
    AnioEscolar,
    EstandarIndicativo,
    PmeEstandarSeleccionado,
    RegistroPublico,
    Taller,
)
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork


def _anio(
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
    return anio


def _anio_editable(
    uow: UnitOfWork, establecimiento_id: str, anio_escolar_id: str
) -> AnioEscolar:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    exigir_editable(anio.estado)
    return anio


def _talleres(uow: UnitOfWork, establecimiento_id: str) -> RepositorioBase[Taller]:
    return RepositorioBase(Taller, uow.requiere_sesion(), Alcance(establecimiento_id))


def _taller(uow: UnitOfWork, establecimiento_id: str, taller_id: str) -> Taller:
    taller = _talleres(uow, establecimiento_id).obtener(taller_id)
    if taller is None:
        raise NoEncontrado("El taller no existe en este establecimiento.")
    return taller


def _accion_del_anio(
    uow: UnitOfWork, establecimiento_id: str, anio_escolar_id: str, accion_id: str
) -> AccionPme:
    accion = uow.requiere_sesion().scalars(
        select(AccionPme).where(
            AccionPme.id == accion_id,
            AccionPme.establecimiento_id == establecimiento_id,
            AccionPme.anio_escolar_id == anio_escolar_id,
        )
    ).first()
    if accion is None:
        raise NoEncontrado("La acción PME no existe en el año escolar seleccionado.")
    return accion


def _codigo_de_accion(uow: UnitOfWork, accion_id: str) -> str:
    codigo = uow.requiere_sesion().scalars(
        select(EstandarIndicativo.codigo)
        .join(
            PmeEstandarSeleccionado,
            PmeEstandarSeleccionado.estandar_id == EstandarIndicativo.id,
        )
        .join(
            AccionPme,
            AccionPme.estandar_seleccionado_id == PmeEstandarSeleccionado.id,
        )
        .where(AccionPme.id == accion_id)
    ).first()
    if codigo is None:
        raise NoEncontrado("La acción PME no existe en este establecimiento.")
    return str(codigo)


def _texto_opcional(valor: str | None, *, campo: str, maximo: int) -> str:
    limpio = " ".join((valor or "").split())
    if len(limpio) > maximo:
        raise DatosInvalidos(f"El campo '{campo}' no puede superar {maximo} caracteres.")
    return limpio


def _descripcion(valor: str | None) -> str:
    return _texto_opcional(valor, campo="descripción", maximo=2000)


def crear_taller(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    accion_pme_id: str,
    tipo: TipoTaller,
    nombre: str,
    descripcion: str = "",
    fecha_inicio: date | None = None,
    fecha_fin: date | None = None,
    lugar: str = "",
    responsable: str = "",
) -> tuple[Taller, str]:
    anio = _anio_editable(uow, establecimiento_id, anio_escolar_id)
    accion = _accion_del_anio(uow, establecimiento_id, anio.id, accion_pme_id)
    validar_fechas(fecha_inicio, fecha_fin)

    taller = _talleres(uow, establecimiento_id).agregar(
        Taller(
            anio_escolar_id=anio.id,
            accion_pme_id=accion.id,
            tipo=tipo,
            nombre=normalizar_texto(nombre, campo="nombre", maximo=200),
            descripcion=_descripcion(descripcion),
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            lugar=_texto_opcional(lugar, campo="lugar", maximo=160),
            responsable=_texto_opcional(responsable, campo="responsable", maximo=120),
        )
    )
    return taller, _codigo_de_accion(uow, accion.id)


def listar_talleres(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    tipo: TipoTaller | None = None,
    accion_pme_id: str | None = None,
) -> list[tuple[Taller, str]]:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    sentencia = (
        select(Taller, EstandarIndicativo.codigo)
        .join(AccionPme, Taller.accion_pme_id == AccionPme.id)
        .join(
            PmeEstandarSeleccionado,
            AccionPme.estandar_seleccionado_id == PmeEstandarSeleccionado.id,
        )
        .join(
            EstandarIndicativo,
            PmeEstandarSeleccionado.estandar_id == EstandarIndicativo.id,
        )
        .where(Taller.establecimiento_id == establecimiento_id)
        .where(Taller.anio_escolar_id == anio.id)
        .order_by(Taller.nombre)
    )
    if tipo is not None:
        sentencia = sentencia.where(Taller.tipo == tipo)
    if accion_pme_id is not None:
        sentencia = sentencia.where(Taller.accion_pme_id == accion_pme_id)
    filas = uow.requiere_sesion().execute(sentencia).all()
    return [(fila[0], str(fila[1])) for fila in filas]


def actualizar_taller(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    taller_id: str,
    accion_pme_id: str | None = None,
    tipo: TipoTaller | None = None,
    nombre: str | None = None,
    descripcion: str | None = None,
    fecha_inicio: date | None = None,
    fecha_fin: date | None = None,
    lugar: str | None = None,
    responsable: str | None = None,
) -> tuple[Taller, str]:
    taller = _taller(uow, establecimiento_id, taller_id)
    anio = _anio_editable(uow, establecimiento_id, taller.anio_escolar_id)

    if accion_pme_id is not None:
        accion = _accion_del_anio(uow, establecimiento_id, anio.id, accion_pme_id)
        taller.accion_pme_id = accion.id
    if tipo is not None:
        taller.tipo = tipo
    if nombre is not None:
        taller.nombre = normalizar_texto(nombre, campo="nombre", maximo=200)
    if descripcion is not None:
        taller.descripcion = _descripcion(descripcion)

    inicio = fecha_inicio if fecha_inicio is not None else taller.fecha_inicio
    fin = fecha_fin if fecha_fin is not None else taller.fecha_fin
    validar_fechas(inicio, fin)
    if fecha_inicio is not None:
        taller.fecha_inicio = fecha_inicio
    if fecha_fin is not None:
        taller.fecha_fin = fecha_fin

    if lugar is not None:
        taller.lugar = _texto_opcional(lugar, campo="lugar", maximo=160)
    if responsable is not None:
        taller.responsable = _texto_opcional(
            responsable, campo="responsable", maximo=120
        )

    uow.requiere_sesion().flush()
    return taller, _codigo_de_accion(uow, taller.accion_pme_id)


def eliminar_taller(
    uow: UnitOfWork, *, establecimiento_id: str, taller_id: str
) -> tuple[Taller, str]:
    taller = _taller(uow, establecimiento_id, taller_id)
    _anio_editable(uow, establecimiento_id, taller.anio_escolar_id)
    if taller.sesion_publica_id is not None:
        firmas = uow.requiere_sesion().scalars(
            select(RegistroPublico).where(
                RegistroPublico.sesion_id == taller.sesion_publica_id
            )
        ).first()
        if firmas is not None:
            raise Conflicto(
                "El taller tiene asistencias firmadas; conserva la evidencia."
            )
    codigo = _codigo_de_accion(uow, taller.accion_pme_id)
    _talleres(uow, establecimiento_id).eliminar(taller)
    return taller, codigo


def crear_acceso_taller(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    taller_id: str,
    creada_por_id: str,
    minutos_vigencia: int = accesos.MINUTOS_POR_DEFECTO,
) -> accesos.AccesoCreado:
    taller = _taller(uow, establecimiento_id, taller_id)
    _anio_editable(uow, establecimiento_id, taller.anio_escolar_id)
    if taller.sesion_publica_id is not None:
        raise Conflicto(
            "El taller ya tiene un enlace de asistencia. "
            "Si necesitas otro, crea un nuevo taller."
        )
    creado = accesos.crear(
        uow,
        establecimiento_id=establecimiento_id,
        tipo=TipoAcceso.SALIDA,
        titulo=f"Asistencia · {taller.nombre}"[:200],
        creada_por_id=creada_por_id,
        minutos_vigencia=minutos_vigencia,
    )
    taller.sesion_publica_id = creado.sesion.id
    uow.requiere_sesion().flush()
    return creado
