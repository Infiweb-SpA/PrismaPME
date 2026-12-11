"""Repositorio base con alcance obligatorio por establecimiento (ADR-001).

Regla: si el modelo tiene columna ``establecimiento_id``, no se puede construir
el repositorio sin un ``Alcance``. Así el aislamiento no depende de que cada
endpoint se acuerde de filtrar.
"""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.orm import Session

from prismapme.infrastructure.db.base import Base
from prismapme.infrastructure.db.unit_of_work import Alcance

ModeloT = TypeVar("ModeloT", bound=Base)

CAMPO_ALCANCE = "establecimiento_id"


class AlcanceRequeridoError(RuntimeError):
    """Se intentó operar sobre una entidad con alcance sin declararlo."""


class RepositorioBase(Generic[ModeloT]):
    def __init__(
        self,
        modelo: type[ModeloT],
        sesion: Session,
        alcance: Alcance | None = None,
    ) -> None:
        self.modelo = modelo
        self.sesion = sesion
        self.alcance = alcance

        columnas = sa_inspect(modelo).columns
        self._columnas: Any = columnas
        self._columnas_por_nombre = {columna.name: columna for columna in columnas}
        self._con_alcance = "establecimiento_id" in self._columnas_por_nombre

        if self._con_alcance and alcance is None:
            raise AlcanceRequeridoError(
                f"{modelo.__name__} requiere un Alcance de establecimiento para consultarse"
            )

    def consulta(self) -> Select[Any]:
        sentencia = select(self.modelo)
        if self._con_alcance:
            assert self.alcance is not None
            sentencia = sentencia.where(
                self._columnas_por_nombre["establecimiento_id"]
                == self.alcance.establecimiento_id
            )
        return sentencia

    def obtener(self, identificador: str) -> ModeloT | None:
        sentencia = self.consulta().where(
            self._columnas_por_nombre["id"] == identificador
        )
        return self.sesion.scalars(sentencia).first()

    def listar(self, limite: int = 100, desplazamiento: int = 0) -> list[ModeloT]:
        sentencia = (
            self.consulta()
            .order_by(self._columnas_por_nombre["creado_en"].desc())
            .limit(limite)
            .offset(desplazamiento)
        )
        return list(self.sesion.scalars(sentencia))

    def contar(self) -> int:
        sentencia = select(func.count()).select_from(self.consulta().subquery())
        return int(self.sesion.scalar(sentencia) or 0)

    def filtrar(self, **igualdades: Any) -> list[ModeloT]:
        """Lista los registros del alcance que igualan todos los campos dados."""
        sentencia = self.consulta()
        for campo, valor in igualdades.items():
            columna = self._columnas_por_nombre.get(campo)
            if columna is None:
                raise AttributeError(f"{self.modelo.__name__} no tiene la columna '{campo}'")
            sentencia = sentencia.where(columna == valor)
        return list(self.sesion.scalars(sentencia))

    def agregar(self, entidad: ModeloT) -> ModeloT:
        if self._con_alcance:
            assert self.alcance is not None
            actual = getattr(entidad, CAMPO_ALCANCE, None)
            if actual is None:
                setattr(entidad, CAMPO_ALCANCE, self.alcance.establecimiento_id)
            elif actual != self.alcance.establecimiento_id:
                raise AlcanceRequeridoError(
                    "No se puede escribir en un establecimiento distinto al activo"
                )
        self.sesion.add(entidad)
        self.sesion.flush()
        return entidad

    def eliminar(self, entidad: ModeloT) -> None:
        if self._con_alcance:
            assert self.alcance is not None
            if getattr(entidad, CAMPO_ALCANCE, None) != self.alcance.establecimiento_id:
                raise AlcanceRequeridoError(
                    "No se puede eliminar un registro de otro establecimiento"
                )
        self.sesion.delete(entidad)
        self.sesion.flush()
