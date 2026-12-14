"""Talleres y salidas pedagógicas (T3.1)."""

from __future__ import annotations

from datetime import date

from sqlalchemy import Date, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from prismapme.domain.talleres import TipoTaller
from prismapme.infrastructure.db.base import (
    Base,
    ConAlcanceDeEstablecimiento,
    ConIdentificador,
    ConMarcasDeTiempo,
)


class Taller(ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base):
    """Taller o salida pedagógica de un año, vinculado a una acción PME."""

    __tablename__ = "taller"

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    accion_pme_id: Mapped[str] = mapped_column(
        ForeignKey("pme_accion.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    tipo: Mapped[TipoTaller] = mapped_column(
        Enum(
            TipoTaller,
            name="tipo_taller",
            native_enum=False,
            length=20,
            validate_strings=True,
            create_constraint=True,
        ),
        nullable=False,
    )
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, default="")
    fecha_inicio: Mapped[date | None] = mapped_column(Date, default=None)
    fecha_fin: Mapped[date | None] = mapped_column(Date, default=None)
    lugar: Mapped[str] = mapped_column(String(160), default="")
    responsable: Mapped[str] = mapped_column(String(120), default="")

    def __repr__(self) -> str:
        return f"Taller(nombre={self.nombre!r}, tipo={self.tipo!r})"
