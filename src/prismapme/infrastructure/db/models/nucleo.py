"""Modelos del núcleo: establecimiento y año escolar.

Se adelanta aquí el esquema mínimo porque el alcance por establecimiento
(ADR-001) y el alcance por año escolar (ADR-002) no se pueden probar sin él.
El CRUD, la validación y la interfaz llegan en F1.1.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum

from sqlalchemy import Date, Enum, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from prismapme.infrastructure.db.base import (
    Base,
    ConAlcanceDeEstablecimiento,
    ConIdentificador,
    ConMarcasDeTiempo,
)


class EstadoAnioEscolar(StrEnum):
    PLANIFICACION = "PLANIFICACION"
    ACTIVO = "ACTIVO"
    CERRADO = "CERRADO"


class Establecimiento(ConIdentificador, ConMarcasDeTiempo, Base):
    """Entidad raíz del sistema. No está sujeta a alcance: es el alcance."""

    __tablename__ = "establecimiento"

    nombre: Mapped[str] = mapped_column(String(200))
    rut: Mapped[str | None] = mapped_column(String(12), unique=True)
    activo: Mapped[bool] = mapped_column(default=True)

    anios: Mapped[list[AnioEscolar]] = relationship(
        back_populates="establecimiento",
        order_by="AnioEscolar.nombre",
    )

    def __repr__(self) -> str:
        return f"Establecimiento(id={self.id!r}, nombre={self.nombre!r})"


class AnioEscolar(ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base):
    """Ciclo anual. Solo uno activo por establecimiento (ADR-002).

    La unicidad del año activo se valida en el caso de uso de F1.1, porque el
    índice parcial no es portable entre SQLite y Postgres.
    """

    __tablename__ = "anio_escolar"
    __table_args__ = (UniqueConstraint("establecimiento_id", "nombre"),)

    nombre: Mapped[str] = mapped_column(String(20))
    estado: Mapped[EstadoAnioEscolar] = mapped_column(
        Enum(
            EstadoAnioEscolar,
            name="estado_anio_escolar",
            native_enum=False,
            length=20,
            validate_strings=True,
            create_constraint=True,
        ),
        default=EstadoAnioEscolar.PLANIFICACION,
    )
    fecha_inicio: Mapped[date | None] = mapped_column(Date)
    fecha_fin: Mapped[date | None] = mapped_column(Date)

    establecimiento: Mapped[Establecimiento] = relationship(back_populates="anios")

    def __repr__(self) -> str:
        return f"AnioEscolar(id={self.id!r}, nombre={self.nombre!r}, estado={self.estado})"
