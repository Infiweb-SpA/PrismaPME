"""Derivaciones, fichas y seguimiento psicosocial (T5.2).

Los textos clínicos viven en tablas separadas de la nómina general y se
guardan cifrados en reposo (ADR-008).
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import Date, Enum, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from prismapme.domain.psicosocial import EstadoDerivacion
from prismapme.infrastructure.db.base import (
    Base,
    ConAlcanceDeEstablecimiento,
    ConIdentificador,
    ConMarcasDeTiempo,
)


class DerivacionPsicosocial(
    ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base
):
    """Cabecera de una derivación psicosocial; el motivo se guarda cifrado."""

    __tablename__ = "derivacion_psicosocial"

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    estudiante_id: Mapped[str] = mapped_column(
        ForeignKey("estudiante.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    creada_por_id: Mapped[str | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), default=None
    )
    motivo: Mapped[str] = mapped_column(Text, nullable=False)
    estado: Mapped[EstadoDerivacion] = mapped_column(
        Enum(
            EstadoDerivacion,
            name="estado_derivacion",
            native_enum=False,
            length=20,
            validate_strings=True,
            create_constraint=True,
        ),
        default=EstadoDerivacion.PENDIENTE,
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"DerivacionPsicosocial(estado={self.estado!r})"


class FichaPsicosocial(
    ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base
):
    """Ficha clínica confidencial, una por derivación, con campos cifrados."""

    __tablename__ = "ficha_psicosocial"
    __table_args__ = (UniqueConstraint("derivacion_id"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    derivacion_id: Mapped[str] = mapped_column(
        ForeignKey("derivacion_psicosocial.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    antecedentes: Mapped[str] = mapped_column(Text, default="")
    observaciones: Mapped[str] = mapped_column(Text, default="")
    plan_intervencion: Mapped[str] = mapped_column(Text, default="")


class SeguimientoPsicosocial(
    ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base
):
    """Entrada de seguimiento de una derivación, con descripción cifrada."""

    __tablename__ = "seguimiento_psicosocial"

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    derivacion_id: Mapped[str] = mapped_column(
        ForeignKey("derivacion_psicosocial.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    creada_por_id: Mapped[str | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), default=None
    )
