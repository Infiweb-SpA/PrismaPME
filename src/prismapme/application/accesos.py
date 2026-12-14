"""Accesos públicos: sesiones reutilizables con token temporal (F1.6).

Un enlace por actividad, reutilizable por muchas personas, con vencimiento
**absoluto** (no por inactividad) y cierre manual. El token en claro se devuelve
una sola vez; en base solo vive su SHA-256.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from prismapme.application import evidencias
from prismapme.domain.accesos import TipoAcceso
from prismapme.domain.firmas import MetodoFirma
from prismapme.domain.nucleo.rut import normalizar_rut, validar_rut
from prismapme.errores import Conflicto, DatosInvalidos, NoEncontrado
from prismapme.infrastructure.db.models import (
    AnioEscolar,
    EstadoAnioEscolar,
    EvidenciaFirma,
    RegistroPublico,
    SesionPublica,
    Usuario,
)
from prismapme.infrastructure.db.repository import RepositorioBase
from prismapme.infrastructure.db.unit_of_work import Alcance, UnitOfWork
from prismapme.infrastructure.security.tokens import (
    generar_refresh_token,
    hash_refresh_token,
)

MINUTOS_POR_DEFECTO = 30
MINUTOS_MAXIMOS = 480
LARGO_MINIMO_TITULO = 3


@dataclass(frozen=True)
class AccesoCreado:
    sesion: SesionPublica
    token: str


@dataclass(frozen=True)
class FirmaRegistrada:
    """La firma y su evidencia: se crean en la misma transacción."""

    registro: RegistroPublico
    evidencia: EvidenciaFirma


def _sesiones(uow: UnitOfWork, establecimiento_id: str) -> RepositorioBase[SesionPublica]:
    return RepositorioBase(
        SesionPublica, uow.requiere_sesion(), Alcance(establecimiento_id)
    )


def anio_activo(sesion: Session, establecimiento_id: str) -> AnioEscolar:
    encontrados = list(
        sesion.scalars(
            select(AnioEscolar).where(
                AnioEscolar.establecimiento_id == establecimiento_id,
                AnioEscolar.estado == EstadoAnioEscolar.ACTIVO,
            )
        )
    )
    if not encontrados:
        raise Conflicto(
            "El establecimiento no tiene un año escolar activo. Actívalo antes de crear accesos."
        )
    return encontrados[0]


def crear(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    tipo: TipoAcceso,
    titulo: str,
    creada_por_id: str,
    minutos_vigencia: int = MINUTOS_POR_DEFECTO,
) -> AccesoCreado:
    titulo_limpio = " ".join(titulo.split())
    if len(titulo_limpio) < LARGO_MINIMO_TITULO:
        raise DatosInvalidos(
            f"El título debe tener al menos {LARGO_MINIMO_TITULO} caracteres."
        )
    if not 1 <= minutos_vigencia <= MINUTOS_MAXIMOS:
        raise DatosInvalidos(
            f"La vigencia debe estar entre 1 y {MINUTOS_MAXIMOS} minutos."
        )

    sesion = uow.requiere_sesion()
    anio = anio_activo(sesion, establecimiento_id)

    if sesion.get(Usuario, creada_por_id) is None:
        raise NoEncontrado("El usuario no existe.")

    ahora = datetime.now(UTC)
    token = generar_refresh_token()

    entidad = _sesiones(uow, establecimiento_id).agregar(
        SesionPublica(
            anio_escolar_id=anio.id,
            tipo=tipo,
            titulo=titulo_limpio,
            token_hash=hash_refresh_token(token),
            creada_por_id=creada_por_id,
            expira_en=ahora + timedelta(minutes=minutos_vigencia),
        )
    )

    return AccesoCreado(sesion=entidad, token=token)


def listar(uow: UnitOfWork, establecimiento_id: str) -> list[SesionPublica]:
    return _sesiones(uow, establecimiento_id).listar()


def _obtener(
    repositorio: RepositorioBase[SesionPublica], sesion_id: str
) -> SesionPublica:
    entidad = repositorio.obtener(sesion_id)
    if entidad is None:
        raise NoEncontrado("La sesión de acceso no existe.")
    return entidad


def cerrar(
    uow: UnitOfWork, *, establecimiento_id: str, sesion_id: str
) -> SesionPublica:
    entidad = _obtener(_sesiones(uow, establecimiento_id), sesion_id)
    if entidad.cerrada_en is None:
        entidad.cerrada_en = datetime.now(UTC)
        uow.requiere_sesion().flush()
    return entidad


def registros(
    uow: UnitOfWork, *, establecimiento_id: str, sesion_id: str
) -> list[RegistroPublico]:
    entidad = _obtener(_sesiones(uow, establecimiento_id), sesion_id)
    sentencia = (
        select(RegistroPublico)
        .where(RegistroPublico.sesion_id == entidad.id)
        .order_by(RegistroPublico.creado_en)
    )
    return list(uow.requiere_sesion().scalars(sentencia))


# --- lado público (sin autenticación) -------------------------------------


def _validar_abierta(entidad: SesionPublica) -> None:
    """La actividad debe aceptar firmas: ni cerrada ni vencida."""
    if entidad.cerrada_en is not None:
        raise Conflicto("La actividad ya fue cerrada por el responsable.")
    if entidad.expira_en <= datetime.now(UTC):
        raise Conflicto("La actividad expiró. Pide un enlace nuevo al responsable.")


def por_token(uow: UnitOfWork, token: str) -> SesionPublica:
    """Resuelve un enlace y valida que siga vigente."""
    hash_token = hash_refresh_token(token)
    entidad = uow.requiere_sesion().scalars(
        select(SesionPublica).where(SesionPublica.token_hash == hash_token)
    ).first()

    if entidad is None:
        raise NoEncontrado("El enlace no es válido.")

    _validar_abierta(entidad)
    return entidad


def _registrar_firma(
    uow: UnitOfWork,
    entidad: SesionPublica,
    *,
    run: str,
    nombre: str,
    ip: str | None,
    user_agent: str | None,
    metodo: MetodoFirma,
) -> FirmaRegistrada:
    """Registra la firma y su evidencia, venga de enlace o de pantalla."""
    if not validar_rut(run):
        raise DatosInvalidos("El RUN no es válido: revisa el dígito verificador.")

    nombre_limpio = " ".join(nombre.split())
    if len(nombre_limpio) < 3:
        raise DatosInvalidos("Escribe tu nombre completo.")

    run_normalizado = normalizar_rut(run)
    sesion = uow.requiere_sesion()

    repetido = sesion.scalars(
        select(RegistroPublico).where(
            RegistroPublico.sesion_id == entidad.id,
            RegistroPublico.run == run_normalizado,
        )
    ).first()
    if repetido is not None:
        raise Conflicto("Este RUN ya registró su firma en esta actividad.")

    momento = datetime.now(UTC)
    registro = RegistroPublico(
        sesion_id=entidad.id,
        run=run_normalizado,
        nombre=nombre_limpio,
        ip=ip,
        user_agent=(user_agent or "")[:300],
        creado_en=momento,
    )
    sesion.add(registro)
    sesion.flush()

    evidencia = evidencias.crear(
        uow,
        registro=registro,
        sesion_publica=entidad,
        metodo=metodo,
        ip=ip,
        dispositivo=user_agent,
    )
    return FirmaRegistrada(registro=registro, evidencia=evidencia)


def registrar(
    uow: UnitOfWork,
    *,
    token: str,
    run: str,
    nombre: str,
    ip: str | None,
    user_agent: str | None,
) -> FirmaRegistrada:
    """Firma con un enlace público; la evidencia queda como ``ENLACE``."""
    entidad = por_token(uow, token)
    return _registrar_firma(
        uow,
        entidad,
        run=run,
        nombre=nombre,
        ip=ip,
        user_agent=user_agent,
        metodo=MetodoFirma.ENLACE,
    )


def registrar_presencial(
    uow: UnitOfWork,
    *,
    establecimiento_id: str,
    sesion_id: str,
    run: str,
    nombre: str,
    ip: str | None = None,
    user_agent: str | None = None,
) -> FirmaRegistrada:
    """Firma en pantalla, con el alcance del establecimiento.

    Reutiliza el mismo registro y evidencia que el enlace público, pero exige
    que quien firma esté operando la sesión desde la vista autenticada de la
    actividad. La evidencia queda como ``PANTALLA``.
    """
    entidad = _obtener(_sesiones(uow, establecimiento_id), sesion_id)
    _validar_abierta(entidad)
    return _registrar_firma(
        uow,
        entidad,
        run=run,
        nombre=nombre,
        ip=ip,
        user_agent=user_agent,
        metodo=MetodoFirma.PANTALLA,
    )
