"""Casos de uso del núcleo: establecimientos y año escolar.

No conocen HTTP ni SQLAlchemy: reciben un `UnitOfWork` y aplican reglas de
dominio. Los errores esperados son `DatosInvalidos`, `NoEncontrado` y
`Conflicto`, que la capa HTTP traduce a Problem Details.
"""

from __future__ import annotations

from datetime import date
from typing import Any

from prismapme.application import rbac
from prismapme.domain.nucleo.estados import EstadoAnioEscolar
from prismapme.domain.nucleo.reglas import exigir_editable, exigir_transicion
from prismapme.domain.nucleo.rut import normalizar_rut, validar_rut
from prismapme.domain.seguridad.catalogo import RolSistema
from prismapme.errores import Conflicto, DatosInvalidos, NoEncontrado
from prismapme.infrastructure.db.models import AnioEscolar, Establecimiento
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork

LARGO_MAXIMO_NOMBRE = 200
LARGO_MINIMO_ANIO = 4


def _establecimientos(uow: UnitOfWork) -> RepositorioBase[Establecimiento]:
    return RepositorioBase(Establecimiento, uow.requiere_sesion())


def _anios(uow: UnitOfWork, establecimiento_id: str) -> RepositorioBase[AnioEscolar]:
    return RepositorioBase(AnioEscolar, uow.requiere_sesion(), Alcance(establecimiento_id))


# --- establecimientos ------------------------------------------------------


def listar_establecimientos(
    uow: UnitOfWork, *, autorizados: set[str] | None = None
) -> list[Establecimiento]:
    entidades = _establecimientos(uow).listar()
    if autorizados is None:
        return entidades
    return [entidad for entidad in entidades if entidad.id in autorizados]


def obtener_establecimiento(uow: UnitOfWork, establecimiento_id: str) -> Establecimiento:
    establecimiento = _establecimientos(uow).obtener(establecimiento_id)
    if establecimiento is None:
        raise NoEncontrado("El establecimiento no existe.")
    return establecimiento


def crear_establecimiento(
    uow: UnitOfWork, *, nombre: str, rut: str | None = None, creador_id: str | None = None
) -> Establecimiento:
    nombre_limpio = " ".join(nombre.split())
    if len(nombre_limpio) < 2:
        raise DatosInvalidos("El nombre del establecimiento debe tener al menos 2 caracteres.")
    if len(nombre_limpio) > LARGO_MAXIMO_NOMBRE:
        raise DatosInvalidos(
            f"El nombre no puede superar {LARGO_MAXIMO_NOMBRE} caracteres."
        )

    repositorio = _establecimientos(uow)
    rut_normalizado: str | None = None
    if rut and rut.strip():
        if not validar_rut(rut):
            raise DatosInvalidos("El RUT no es válido: revisa el dígito verificador.")
        rut_normalizado = normalizar_rut(rut)
        if repositorio.filtrar(rut=rut_normalizado):
            raise Conflicto("Ya existe un establecimiento con ese RUT.")

    return repositorio.agregar(
        Establecimiento(nombre=nombre_limpio, rut=rut_normalizado)
    )


def crear_establecimiento_con_dueno(
    uow: UnitOfWork,
    *,
    nombre: str,
    rut: str | None,
    creador_id: str,
) -> Establecimiento:
    """Crea el establecimiento y deja al creador como Sostenedor de él.

    Quien crea un establecimiento debe poder administrarlo; de lo contrario
    quedaría sin acceso a lo que acaba de crear.
    """
    establecimiento = crear_establecimiento(
        uow, nombre=nombre, rut=rut, creador_id=creador_id
    )
    rbac.asignar_rol(
        uow,
        usuario_id=creador_id,
        rol_nombre=RolSistema.SOSTENEDOR.value,
        establecimiento_id=establecimiento.id,
    )
    return establecimiento


# --- año escolar -----------------------------------------------------------


def _obtener_anio(
    repositorio: RepositorioBase[AnioEscolar], anio_id: str
) -> AnioEscolar:
    anio = repositorio.obtener(anio_id)
    if anio is None:
        raise NoEncontrado("El año escolar no existe en este establecimiento.")
    return anio


def listar_anios(uow: UnitOfWork, establecimiento_id: str) -> list[AnioEscolar]:
    obtener_establecimiento(uow, establecimiento_id)
    return _anios(uow, establecimiento_id).listar()


def crear_anio(
    uow: UnitOfWork,
    establecimiento_id: str,
    *,
    nombre: str,
    fecha_inicio: date | None = None,
    fecha_fin: date | None = None,
) -> AnioEscolar:
    obtener_establecimiento(uow, establecimiento_id)

    nombre_limpio = nombre.strip()
    if len(nombre_limpio) < LARGO_MINIMO_ANIO:
        raise DatosInvalidos(
            f"El nombre del año debe tener al menos {LARGO_MINIMO_ANIO} "
            "caracteres (por ejemplo, 2026)."
        )
    if fecha_inicio and fecha_fin and fecha_fin < fecha_inicio:
        raise DatosInvalidos("La fecha de término no puede ser anterior a la de inicio.")

    repositorio = _anios(uow, establecimiento_id)
    if repositorio.filtrar(nombre=nombre_limpio):
        raise Conflicto("Ya existe un año con ese nombre en este establecimiento.")

    return repositorio.agregar(
        AnioEscolar(
            nombre=nombre_limpio,
            estado=EstadoAnioEscolar.PLANIFICACION,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
        )
    )


def actualizar_anio(
    uow: UnitOfWork,
    establecimiento_id: str,
    anio_id: str,
    cambios: dict[str, Any],
) -> AnioEscolar:
    obtener_establecimiento(uow, establecimiento_id)
    repositorio = _anios(uow, establecimiento_id)
    anio = _obtener_anio(repositorio, anio_id)

    exigir_editable(anio.estado)

    if "nombre" in cambios:
        nombre_limpio = str(cambios["nombre"]).strip()
        if len(nombre_limpio) < LARGO_MINIMO_ANIO:
            raise DatosInvalidos(
                f"El nombre del año debe tener al menos {LARGO_MINIMO_ANIO} caracteres."
            )
        duplicados = [
            otro
            for otro in repositorio.filtrar(nombre=nombre_limpio)
            if otro.id != anio.id
        ]
        if duplicados:
            raise Conflicto("Ya existe un año con ese nombre en este establecimiento.")
        anio.nombre = nombre_limpio

    inicio = cambios.get("fecha_inicio", anio.fecha_inicio)
    fin = cambios.get("fecha_fin", anio.fecha_fin)
    if inicio and fin and fin < inicio:
        raise DatosInvalidos("La fecha de término no puede ser anterior a la de inicio.")

    if "fecha_inicio" in cambios:
        anio.fecha_inicio = cambios["fecha_inicio"]
    if "fecha_fin" in cambios:
        anio.fecha_fin = cambios["fecha_fin"]

    uow.requiere_sesion().flush()
    return anio


def activar_anio(
    uow: UnitOfWork, establecimiento_id: str, anio_id: str
) -> AnioEscolar:
    obtener_establecimiento(uow, establecimiento_id)
    repositorio = _anios(uow, establecimiento_id)
    anio = _obtener_anio(repositorio, anio_id)

    exigir_transicion(anio.estado, EstadoAnioEscolar.ACTIVO)

    otros_activos = [
        otro
        for otro in repositorio.filtrar(estado=EstadoAnioEscolar.ACTIVO)
        if otro.id != anio.id
    ]
    if otros_activos:
        raise Conflicto(
            f"El año {otros_activos[0].nombre} ya está activo. "
            "Ciérralo antes de activar otro."
        )

    anio.estado = EstadoAnioEscolar.ACTIVO
    uow.requiere_sesion().flush()
    return anio


def cerrar_anio(uow: UnitOfWork, establecimiento_id: str, anio_id: str) -> AnioEscolar:
    obtener_establecimiento(uow, establecimiento_id)
    repositorio = _anios(uow, establecimiento_id)
    anio = _obtener_anio(repositorio, anio_id)

    exigir_transicion(anio.estado, EstadoAnioEscolar.CERRADO)

    anio.estado = EstadoAnioEscolar.CERRADO
    uow.requiere_sesion().flush()
    return anio
