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


class Estudiante(ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base):
    """Estudiante matriculado en un curso de un año escolar (T2.0.2).

    El RUN es único dentro del establecimiento y año: un mismo estudiante que
    repite curso aparece una vez por año.
    """

    __tablename__ = "estudiante"
    __table_args__ = (UniqueConstraint("anio_escolar_id", "run"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    curso_id: Mapped[str] = mapped_column(
        ForeignKey("curso.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    run: Mapped[str] = mapped_column(String(12), nullable=False)
    nombres: Mapped[str] = mapped_column(String(120), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(120), nullable=False)

    def __repr__(self) -> str:
        return f"Estudiante(run={self.run!r})"
