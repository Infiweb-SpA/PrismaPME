"""Unit of Work: una transacción por caso de uso.

Evita que los casos de uso hagan ``commit`` a mitad de camino y deja un único
punto donde se decide confirmar o revertir.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import TracebackType

from sqlalchemy.orm import Session, sessionmaker


@dataclass(frozen=True)
class Alcance:
    """Contexto obligatorio de toda entidad con datos de establecimiento (ADR-001/002).

    Se construye a partir de la sesión autenticada, nunca desde lo que envía el
    cliente. ``anio_escolar_id`` es opcional porque los catálogos globales no
    dependen de un año concreto.
    """

    establecimiento_id: str
    anio_escolar_id: str | None = None


class UnitOfWork:
    """Contexto transaccional.

    Uso::

        with UnitOfWork(fabrica, alcance) as uow:
            repositorio = RepositorioBase(AnioEscolar, uow.sesion, uow.alcance)
            repositorio.agregar(anio)
        # commit automático al salir sin excepción
    """

    def __init__(
        self,
        fabrica: sessionmaker[Session],
        alcance: Alcance | None = None,
    ) -> None:
        self._fabrica = fabrica
        self.alcance = alcance
        self.sesion: Session | None = None

    def __enter__(self) -> UnitOfWork:
        self.sesion = self._fabrica()
        return self

    def __exit__(
        self,
        tipo_excepcion: type[BaseException] | None,
        excepcion: BaseException | None,
        traza: TracebackType | None,
    ) -> None:
        assert self.sesion is not None
        try:
            if tipo_excepcion is None:
                self.sesion.commit()
            else:
                self.sesion.rollback()
        finally:
            self.sesion.close()
            self.sesion = None

    def requiere_sesion(self) -> Session:
        if self.sesion is None:
            raise RuntimeError("El UnitOfWork debe usarse dentro de un bloque 'with'")
        return self.sesion

    def confirmar(self) -> None:
        """Commit parcial explícito. Poco frecuente: preferir el commit de salida."""
        self.requiere_sesion().commit()

    def revertir(self) -> None:
        self.requiere_sesion().rollback()
