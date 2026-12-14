"""Ingesta Appoderado: plantillas, importaciones y registros (T4.1)."""

from __future__ import annotations

from sqlalchemy import Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from prismapme.infrastructure.db.base import (
    Base,
    ConAlcanceDeEstablecimiento,
    ConIdentificador,
    ConMarcasDeTiempo,
)


class PlantillaImportacion(
    ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base
):
    """Plantilla reutilizable de mapeo de columnas por establecimiento."""

    __tablename__ = "plantilla_importacion"
    __table_args__ = (UniqueConstraint("establecimiento_id", "nombre"),)

    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, default="")
    mapeo: Mapped[str] = mapped_column(Text, nullable=False)

    def __repr__(self) -> str:
        return f"PlantillaImportacion(nombre={self.nombre!r})"


class IngestaAppoderado(
    ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base
):
    """Cabecera de una carga confirmada desde un archivo CSV/XLSX."""

    __tablename__ = "ingesta_appoderado"

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    plantilla_id: Mapped[str | None] = mapped_column(
        ForeignKey("plantilla_importacion.id", ondelete="SET NULL"),
        default=None,
        index=True,
    )
    creada_por_id: Mapped[str | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), default=None
    )
    nombre_archivo: Mapped[str] = mapped_column(String(255), nullable=False)
    mapeo: Mapped[str] = mapped_column(Text, nullable=False)
    total_filas: Mapped[int] = mapped_column(Integer, nullable=False)
    registros_creados: Mapped[int] = mapped_column(Integer, nullable=False)


class RegistroAcademico(
    ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base
):
    """Nota, asistencia o anotación importada de Appoderado."""

    __tablename__ = "registro_academico"

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    ingesta_id: Mapped[str] = mapped_column(
        ForeignKey("ingesta_appoderado.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    estudiante_id: Mapped[str] = mapped_column(
        ForeignKey("estudiante.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    periodo: Mapped[str] = mapped_column(String(50), default="General")
    asignatura: Mapped[str] = mapped_column(String(80), default="")
    nota: Mapped[float | None] = mapped_column(Float, default=None)
    asistencia: Mapped[float | None] = mapped_column(Float, default=None)
    anotacion: Mapped[str | None] = mapped_column(Text, default=None)
