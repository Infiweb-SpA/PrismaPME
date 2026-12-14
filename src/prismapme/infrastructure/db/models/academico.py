"""Cursos de la nómina académica (Fase 2, T2.0.1)."""

from __future__ import annotations

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from prismapme.infrastructure.db.base import (
    Base,
    ConAlcanceDeEstablecimiento,
    ConIdentificador,
    ConMarcasDeTiempo,
)


class Curso(ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base):
    """Curso de un año escolar concreto (por ejemplo, «1° Medio A»)."""

    __tablename__ = "curso"
    __table_args__ = (UniqueConstraint("anio_escolar_id", "nombre"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    nombre: Mapped[str] = mapped_column(String(80), nullable=False)
    nivel: Mapped[str] = mapped_column(String(40), default="")

    def __repr__(self) -> str:
        return f"Curso(nombre={self.nombre!r})"
