"""Evidencia de firma: creación, consulta y verificación (F1.7).

La evidencia es **append-only**: no hay operaciones de modificación ni borrado.
Verificar una evidencia consiste en recalcular la huella desde los datos
guardados (evidencia + registro + actividad) y compararla con la almacenada; si
alguien alteró cualquiera de esas filas, la comparación falla.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from prismapme.domain.firmas import MetodoFirma
from prismapme.domain.firmas.huella import (
    VERSION_HUELLA,
    calcular_huella,
    construir_carga,
)
from prismapme.errores import NoEncontrado
from prismapme.infrastructure.db.models import (
    EvidenciaFirma,
    RegistroPublico,
    SesionPublica,
)
from prismapme.infrastructure.db.types import nuevo_id
from prismapme.infrastructure.db.unit_of_work import UnitOfWork

LARGO_MAXIMO_DISPOSITIVO = 300


@dataclass(frozen=True)
class Verificacion:
    """Evidencia junto al resultado de recalcular su huella."""

    evidencia: EvidenciaFirma
    integra: bool


def _carga(
    evidencia: EvidenciaFirma,
    registro: RegistroPublico,
    sesion_publica: SesionPublica,
) -> dict[str, Any]:
    return construir_carga(
        version=evidencia.version_huella,
        evidencia_id=evidencia.id,
        registro_id=registro.id,
        sesion_id=sesion_publica.id,
        establecimiento_id=evidencia.establecimiento_id,
        anio_escolar_id=evidencia.anio_escolar_id,
        tipo=sesion_publica.tipo.value,
        titulo=sesion_publica.titulo,
        run=evidencia.run,
        nombre=registro.nombre,
        metodo=evidencia.metodo.value,
        ip=evidencia.ip,
        dispositivo=evidencia.dispositivo,
        token_hash=evidencia.token_hash,
        firmado_en=evidencia.firmado_en,
    )


def crear(
    uow: UnitOfWork,
    *,
    registro: RegistroPublico,
    sesion_publica: SesionPublica,
    metodo: MetodoFirma,
    ip: str | None,
    dispositivo: str | None,
) -> EvidenciaFirma:
    """Crea la evidencia de una firma dentro de la misma transacción.

    El identificador se genera antes de insertar porque forma parte de la carga
    que se firma: una huella no puede depender de un valor que aún no existe.
    """
    evidencia = EvidenciaFirma(
        id=nuevo_id(),
        registro_publico_id=registro.id,
        sesion_publica_id=sesion_publica.id,
        establecimiento_id=sesion_publica.establecimiento_id,
        anio_escolar_id=sesion_publica.anio_escolar_id,
        run=registro.run,
        metodo=metodo,
        version_huella=VERSION_HUELLA,
        token_hash=sesion_publica.token_hash,
        ip=ip,
        dispositivo=(dispositivo or "")[:LARGO_MAXIMO_DISPOSITIVO],
        firmado_en=registro.creado_en,
    )
    evidencia.hash_sha256 = calcular_huella(
        _carga(evidencia, registro, sesion_publica)
    )

    sesion = uow.requiere_sesion()
    sesion.add(evidencia)
    sesion.flush()
    return evidencia


def verificar(sesion: Session, evidencia: EvidenciaFirma) -> bool:
    """Recalcula la huella y la compara con la guardada.

    Devuelve ``False`` también si falta el registro o la actividad de origen: sin
    ellos la evidencia ya no se puede acreditar.
    """
    if evidencia.version_huella != VERSION_HUELLA:
        return False

    registro = sesion.get(RegistroPublico, evidencia.registro_publico_id)
    sesion_publica = sesion.get(SesionPublica, evidencia.sesion_publica_id)
    if registro is None or sesion_publica is None:
        return False

    return calcular_huella(_carga(evidencia, registro, sesion_publica)) == (
        evidencia.hash_sha256
    )


def _verificar_en_lote(
    sesion: Session, evidencias: list[EvidenciaFirma]
) -> list[Verificacion]:
    """Verifica muchas evidencias con tres consultas, no tres por evidencia.

    La vista administrativa puede listar cientos de firmas: pedir los registros
    y las actividades de una vez evita el N+1.
    """
    if not evidencias:
        return []

    registros = {
        registro.id: registro
        for registro in sesion.scalars(
            select(RegistroPublico).where(
                RegistroPublico.id.in_(
                    {evidencia.registro_publico_id for evidencia in evidencias}
                )
            )
        )
    }
    actividades = {
        actividad.id: actividad
        for actividad in sesion.scalars(
            select(SesionPublica).where(
                SesionPublica.id.in_(
                    {evidencia.sesion_publica_id for evidencia in evidencias}
                )
            )
        )
    }

    resultados: list[Verificacion] = []
    for evidencia in evidencias:
        registro = registros.get(evidencia.registro_publico_id)
        actividad = actividades.get(evidencia.sesion_publica_id)
        integra = (
            evidencia.version_huella == VERSION_HUELLA
            and registro is not None
            and actividad is not None
            and calcular_huella(_carga(evidencia, registro, actividad))
            == evidencia.hash_sha256
        )
        resultados.append(Verificacion(evidencia=evidencia, integra=integra))
    return resultados


def por_id(
    uow: UnitOfWork,
    evidencia_id: str,
    *,
    establecimiento_id: str | None = None,
) -> Verificacion:
    """Busca una evidencia y la verifica.

    Con ``establecimiento_id`` la búsqueda queda acotada a ese establecimiento
    (vista administrativa); sin él, el acceso es por identificador (comprobante
    público).
    """
    sentencia = select(EvidenciaFirma).where(EvidenciaFirma.id == evidencia_id)
    if establecimiento_id is not None:
        sentencia = sentencia.where(
            EvidenciaFirma.establecimiento_id == establecimiento_id
        )

    sesion = uow.requiere_sesion()
    evidencia = sesion.scalars(sentencia).first()
    if evidencia is None:
        raise NoEncontrado("La evidencia no existe.")
    return Verificacion(evidencia=evidencia, integra=verificar(sesion, evidencia))


def de_sesion(
    uow: UnitOfWork, *, establecimiento_id: str, sesion_id: str
) -> list[Verificacion]:
    """Evidencias de una actividad, en orden de firma."""
    sesion = uow.requiere_sesion()
    actividad = sesion.scalars(
        select(SesionPublica).where(
            SesionPublica.id == sesion_id,
            SesionPublica.establecimiento_id == establecimiento_id,
        )
    ).first()
    if actividad is None:
        raise NoEncontrado("La sesión de acceso no existe.")

    evidencias = list(
        sesion.scalars(
            select(EvidenciaFirma)
            .where(EvidenciaFirma.sesion_publica_id == actividad.id)
            .order_by(EvidenciaFirma.firmado_en)
        )
    )
    return _verificar_en_lote(sesion, evidencias)


def listar_todas(
    uow: UnitOfWork,
    *,
    establecimiento_id: str | None = None,
    sesion_id: str | None = None,
    limite: int = 1000,
) -> list[Verificacion]:
    """Evidencias de la base, verificadas en lote (herramienta de auditoría)."""
    sentencia = (
        select(EvidenciaFirma).order_by(EvidenciaFirma.firmado_en).limit(limite)
    )
    if establecimiento_id is not None:
        sentencia = sentencia.where(
            EvidenciaFirma.establecimiento_id == establecimiento_id
        )
    if sesion_id is not None:
        sentencia = sentencia.where(EvidenciaFirma.sesion_publica_id == sesion_id)

    sesion = uow.requiere_sesion()
    return _verificar_en_lote(sesion, list(sesion.scalars(sentencia)))
