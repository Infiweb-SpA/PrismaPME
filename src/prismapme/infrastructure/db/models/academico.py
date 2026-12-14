"""Cursos de la nómina académica (Fase 2, T2.0.1)."""

from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint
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


class Apoderado(ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base):
    """Apoderado del establecimiento (T2.0.3). El RUN es único por colegio."""

    __tablename__ = "apoderado"
    __table_args__ = (UniqueConstraint("establecimiento_id", "run"),)

    run: Mapped[str] = mapped_column(String(12), nullable=False)
    nombres: Mapped[str] = mapped_column(String(120), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(120), nullable=False)
    correo: Mapped[str | None] = mapped_column(String(254), default=None)
    telefono: Mapped[str | None] = mapped_column(String(30), default=None)

    def __repr__(self) -> str:
        return f"Apoderado(run={self.run!r})"


class EstudianteApoderado(
    ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base
):
    """Vínculo N:M entre estudiante y apoderado con parentesco y titularidad."""

    __tablename__ = "estudiante_apoderado"
    __table_args__ = (UniqueConstraint("estudiante_id", "apoderado_id"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    estudiante_id: Mapped[str] = mapped_column(
        ForeignKey("estudiante.id", ondelete="CASCADE"), nullable=False, index=True
    )
    apoderado_id: Mapped[str] = mapped_column(
        ForeignKey("apoderado.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    parentesco: Mapped[str] = mapped_column(String(40), nullable=False)
    es_titular: Mapped[bool] = mapped_column(Boolean, default=False)
