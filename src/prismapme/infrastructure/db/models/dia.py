"""Resultados de los 3 hitos anuales DIA (T4.2)."""

from __future__ import annotations

from sqlalchemy import Enum, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from prismapme.domain.academico.dia import HitoDia
from prismapme.infrastructure.db.base import (
    Base,
    ConAlcanceDeEstablecimiento,
    ConIdentificador,
    ConMarcasDeTiempo,
)


class ResultadoDia(
    ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base
):
    """Resultado de un estudiante en un hito DIA del año escolar."""

    __tablename__ = "resultado_dia"
    __table_args__ = (UniqueConstraint("anio_escolar_id", "estudiante_id", "hito"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    estudiante_id: Mapped[str] = mapped_column(
        ForeignKey("estudiante.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    hito: Mapped[HitoDia] = mapped_column(
        Enum(
            HitoDia,
            name="hito_dia",
            native_enum=False,
            length=20,
            validate_strings=True,
            create_constraint=True,
        ),
        nullable=False,
    )
    puntaje_global: Mapped[float | None] = mapped_column(Float, default=None)

    def __repr__(self) -> str:
        return f"ResultadoDia(hito={self.hito!r}, puntaje={self.puntaje_global!r})"


class ResultadoDiaIndicador(
    ConIdentificador, ConAlcanceDeEstablecimiento, Base
):
    """Puntaje de un resultado DIA en un indicador concreto."""

    __tablename__ = "resultado_dia_indicador"
    __table_args__ = (UniqueConstraint("resultado_dia_id", "nombre"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    resultado_dia_id: Mapped[str] = mapped_column(
        ForeignKey("resultado_dia.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    puntaje: Mapped[float] = mapped_column(Float, nullable=False)
