"""Planes locales, reuniones y acuerdos (T2.4).

La asistencia a una reunión reutiliza el mecanismo de accesos públicos de F1.6
y la evidencia de F1.7: se crea una `SesionPublica` de tipo REUNION y la reunión
guarda su identificador.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import select

from prismapme.application import accesos
from prismapme.domain.accesos import TipoAcceso
from prismapme.domain.nucleo.reglas import exigir_editable
from prismapme.domain.pme.reglas import normalizar_texto
from prismapme.errores import Conflicto, DatosInvalidos, NoEncontrado
from prismapme.infrastructure.db.models import (
    AcuerdoReunion,
    AnioEscolar,
    PlanLocal,
    RegistroPublico,
    ReunionGestion,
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


def _planes(uow: UnitOfWork, establecimiento_id: str) -> RepositorioBase[PlanLocal]:
    return RepositorioBase(
        PlanLocal, uow.requiere_sesion(), Alcance(establecimiento_id)
    )


def _reuniones(
    uow: UnitOfWork, establecimiento_id: str
) -> RepositorioBase[ReunionGestion]:
    return RepositorioBase(
        ReunionGestion, uow.requiere_sesion(), Alcance(establecimiento_id)
    )


def _acuerdos(
    uow: UnitOfWork, establecimiento_id: str
) -> RepositorioBase[AcuerdoReunion]:
    return RepositorioBase(
        AcuerdoReunion, uow.requiere_sesion(), Alcance(establecimiento_id)
    )


def _plan(uow: UnitOfWork, establecimiento_id: str, plan_id: str) -> PlanLocal:
    plan = _planes(uow, establecimiento_id).obtener(plan_id)
    if plan is None:
        raise NoEncontrado("El plan local no existe en este establecimiento.")
    return plan


def _reunion(
    uow: UnitOfWork, establecimiento_id: str, reunion_id: str
) -> ReunionGestion:
    reunion = _reuniones(uow, establecimiento_id).obtener(reunion_id)
    if reunion is None:
        raise NoEncontrado("La reunión no existe en este establecimiento.")
    return reunion


def _descripcion(descripcion: str | None) -> str:
    limpio = " ".join((descripcion or "").split())
    if len(limpio) > 2000:
        raise DatosInvalidos("La descripción no puede superar 2000 caracteres.")
    return limpio


def _responsable_opcional(responsable: str | None) -> str | None:
    if responsable is None:
        return None
    limpio = " ".join(responsable.split())
    if not limpio:
        return None
    return normalizar_texto(limpio, campo="responsable", maximo=120)


# --- planes locales --------------------------------------------------------


def crear_plan(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    anio_escolar_id: str,
    nombre: str,
    descripcion: str = "",
) -> PlanLocal:
    anio = _anio_editable(uow, establecimiento_id, anio_escolar_id)
    nombre_limpio = normalizar_texto(nombre, campo="nombre", maximo=120)
    repetidos = _planes(uow, establecimiento_id).filtrar(
        anio_escolar_id=anio.id, nombre=nombre_limpio
    )
    if repetidos:
        raise Conflicto("Ya existe un plan local con ese nombre en el año escolar.")
    return _planes(uow, establecimiento_id).agregar(
        PlanLocal(
            anio_escolar_id=anio.id,
            nombre=nombre_limpio,
            descripcion=_descripcion(descripcion),
        )
    )


def listar_planes(
    uow: UnitOfWork, *, establecimiento_id: str, anio_escolar_id: str
) -> list[PlanLocal]:
    anio = _anio(uow, establecimiento_id, anio_escolar_id)
    sentencia = (
        _planes(uow, establecimiento_id)
        .consulta()
        .where(PlanLocal.anio_escolar_id == anio.id)
        .order_by(PlanLocal.nombre)
    )
    return list(uow.requiere_sesion().scalars(sentencia))


def actualizar_plan(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    plan_id: str,
    nombre: str | None = None,
    descripcion: str | None = None,
) -> PlanLocal:
    plan = _plan(uow, establecimiento_id, plan_id)
    _anio_editable(uow, establecimiento_id, plan.anio_escolar_id)
    if nombre is not None:
        nombre_limpio = normalizar_texto(nombre, campo="nombre", maximo=120)
        repetidos = [
            otro
            for otro in _planes(uow, establecimiento_id).filtrar(
                anio_escolar_id=plan.anio_escolar_id, nombre=nombre_limpio
            )
            if otro.id != plan.id
        ]
        if repetidos:
            raise Conflicto("Ya existe un plan local con ese nombre en el año escolar.")
        plan.nombre = nombre_limpio
    if descripcion is not None:
        plan.descripcion = _descripcion(descripcion)
    uow.requiere_sesion().flush()
    return plan


def eliminar_plan(
    uow: UnitOfWork, *, establecimiento_id: str, plan_id: str
) -> PlanLocal:
    plan = _plan(uow, establecimiento_id, plan_id)
    _anio_editable(uow, establecimiento_id, plan.anio_escolar_id)
    if _reuniones(uow, establecimiento_id).filtrar(plan_local_id=plan.id):
        raise Conflicto(
            "El plan tiene reuniones registradas. Elimínalas antes de borrarlo."
        )
    _planes(uow, establecimiento_id).eliminar(plan)
    return plan


# --- reuniones -------------------------------------------------------------


def crear_reunion(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    plan_local_id: str,
    titulo: str,
    fecha: date,
    descripcion: str = "",
) -> ReunionGestion:
    plan = _plan(uow, establecimiento_id, plan_local_id)
    _anio_editable(uow, establecimiento_id, plan.anio_escolar_id)
    return _reuniones(uow, establecimiento_id).agregar(
        ReunionGestion(
            plan_local_id=plan.id,
            anio_escolar_id=plan.anio_escolar_id,
            titulo=normalizar_texto(titulo, campo="título", maximo=200),
            fecha=fecha,
            descripcion=_descripcion(descripcion),
        )
    )


def listar_reuniones(
    uow: UnitOfWork, *, establecimiento_id: str, plan_local_id: str
) -> list[ReunionGestion]:
    plan = _plan(uow, establecimiento_id, plan_local_id)
    sentencia = (
        _reuniones(uow, establecimiento_id)
        .consulta()
        .where(ReunionGestion.plan_local_id == plan.id)
        .order_by(ReunionGestion.fecha.desc(), ReunionGestion.titulo)
    )
    return list(uow.requiere_sesion().scalars(sentencia))


def actualizar_reunion(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    reunion_id: str,
    titulo: str | None = None,
    fecha: date | None = None,
    descripcion: str | None = None,
) -> ReunionGestion:
    reunion = _reunion(uow, establecimiento_id, reunion_id)
    _anio_editable(uow, establecimiento_id, reunion.anio_escolar_id)
    if titulo is not None:
        reunion.titulo = normalizar_texto(titulo, campo="título", maximo=200)
    if fecha is not None:
        reunion.fecha = fecha
    if descripcion is not None:
        reunion.descripcion = _descripcion(descripcion)
    uow.requiere_sesion().flush()
    return reunion


def eliminar_reunion(
    uow: UnitOfWork, *, establecimiento_id: str, reunion_id: str
) -> ReunionGestion:
    reunion = _reunion(uow, establecimiento_id, reunion_id)
    _anio_editable(uow, establecimiento_id, reunion.anio_escolar_id)
    if _acuerdos(uow, establecimiento_id).filtrar(reunion_id=reunion.id):
        raise Conflicto(
            "La reunión tiene acuerdos registrados. Elimínalos antes de borrarla."
        )
    if reunion.sesion_publica_id is not None:
        firmas = uow.requiere_sesion().scalars(
            select(RegistroPublico).where(
                RegistroPublico.sesion_id == reunion.sesion_publica_id
            )
        ).first()
        if firmas is not None:
            raise Conflicto(
                "La reunión tiene asistencias firmadas; conserva la evidencia."
            )
    _reuniones(uow, establecimiento_id).eliminar(reunion)
    return reunion


def crear_acceso_reunion(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    reunion_id: str,
    creada_por_id: str,
    minutos_vigencia: int = accesos.MINUTOS_POR_DEFECTO,
) -> accesos.AccesoCreado:
    reunion = _reunion(uow, establecimiento_id, reunion_id)
    _anio_editable(uow, establecimiento_id, reunion.anio_escolar_id)

    if reunion.sesion_publica_id is not None:
        raise Conflicto(
            "La reunión ya tiene un enlace de asistencia. "
            "Si necesitas otro, crea una nueva reunión."
        )

    creado = accesos.crear(
        uow,
        establecimiento_id=establecimiento_id,
        tipo=TipoAcceso.REUNION,
        titulo=f"Asistencia · {reunion.titulo}"[:200],
        creada_por_id=creada_por_id,
        minutos_vigencia=minutos_vigencia,
    )
    reunion.sesion_publica_id = creado.sesion.id
    uow.requiere_sesion().flush()
    return creado


# --- acuerdos --------------------------------------------------------------


def crear_acuerdo(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    reunion_id: str,
    texto: str,
    responsable: str | None = None,
    fecha_compromiso: date | None = None,
) -> AcuerdoReunion:
    reunion = _reunion(uow, establecimiento_id, reunion_id)
    _anio_editable(uow, establecimiento_id, reunion.anio_escolar_id)
    return _acuerdos(uow, establecimiento_id).agregar(
        AcuerdoReunion(
            reunion_id=reunion.id,
            anio_escolar_id=reunion.anio_escolar_id,
            texto=normalizar_texto(texto, campo="acuerdo", maximo=2000),
            responsable=_responsable_opcional(responsable),
            fecha_compromiso=fecha_compromiso,
        )
    )


def listar_acuerdos(
    uow: UnitOfWork, *, establecimiento_id: str, reunion_id: str
) -> list[AcuerdoReunion]:
    reunion = _reunion(uow, establecimiento_id, reunion_id)
    sentencia = (
        _acuerdos(uow, establecimiento_id)
        .consulta()
        .where(AcuerdoReunion.reunion_id == reunion.id)
        .order_by(AcuerdoReunion.creado_en)
    )
    return list(uow.requiere_sesion().scalars(sentencia))


def eliminar_acuerdo(
    uow: UnitOfWork, *, establecimiento_id: str, reunion_id: str, acuerdo_id: str
) -> AcuerdoReunion:
    reunion = _reunion(uow, establecimiento_id, reunion_id)
    _anio_editable(uow, establecimiento_id, reunion.anio_escolar_id)
    acuerdo = next(
        (
            fila
            for fila in _acuerdos(uow, establecimiento_id).filtrar(
                id=acuerdo_id, reunion_id=reunion.id
            )
        ),
        None,
    )
    if acuerdo is None:
        raise NoEncontrado("El acuerdo no existe en esta reunión.")
    _acuerdos(uow, establecimiento_id).eliminar(acuerdo)
    return acuerdo
