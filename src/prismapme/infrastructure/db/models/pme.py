"""Catálogo global de estándares indicativos (T2.1).

Es un catálogo de referencia global (como roles y permisos): no depende de
establecimiento ni de año. Cada estándar guarda su fuente y la página del PDF
oficial para que su trazabilidad sea comprobable.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import (
    Boolean,
    Date,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from prismapme.infrastructure.db.base import (
    Base,
    ConAlcanceDeEstablecimiento,
    ConIdentificador,
    ConMarcasDeTiempo,
)


class DimensionEstandar(ConIdentificador, Base):
    __tablename__ = "dimension_estandar"

    numero: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(80), nullable=False)


class SubdimensionEstandar(ConIdentificador, Base):
    __tablename__ = "subdimension_estandar"

    numero: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    dimension_id: Mapped[str] = mapped_column(
        ForeignKey("dimension_estandar.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )


class EstandarIndicativo(ConIdentificador, Base):
    __tablename__ = "estandar_indicativo"

    codigo: Mapped[str] = mapped_column(String(8), unique=True, nullable=False)
    subdimension_id: Mapped[str] = mapped_column(
        ForeignKey("subdimension_estandar.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    enunciado: Mapped[str] = mapped_column(Text, nullable=False)
    fuente_documento: Mapped[str] = mapped_column(String(300), nullable=False)
    fuente_archivo: Mapped[str] = mapped_column(String(200), nullable=False)
    fuente_pagina: Mapped[int] = mapped_column(Integer, nullable=False)

    def __repr__(self) -> str:
        return f"EstandarIndicativo(codigo={self.codigo!r})"


class PmeAnual(ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base):
    """Contenedor de la selección anual de estándares de un establecimiento."""

    __tablename__ = "pme_anual"
    __table_args__ = (UniqueConstraint("establecimiento_id", "anio_escolar_id"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )


class PmeEstandarSeleccionado(
    ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base
):
    """Estándar elegido para el PME de un año (T2.2)."""

    __tablename__ = "pme_estandar_seleccionado"
    __table_args__ = (UniqueConstraint("pme_anual_id", "estandar_id"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    pme_anual_id: Mapped[str] = mapped_column(
        ForeignKey("pme_anual.id", ondelete="CASCADE"), nullable=False, index=True
    )
    estandar_id: Mapped[str] = mapped_column(
        ForeignKey("estandar_indicativo.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )


class AccionPme(ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base):
    """Acción del PME vinculada a un estándar seleccionado del año (T2.3)."""

    __tablename__ = "pme_accion"

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    estandar_seleccionado_id: Mapped[str] = mapped_column(
        ForeignKey("pme_estandar_seleccionado.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, default="")
    meta: Mapped[str] = mapped_column(Text, nullable=False)
    responsable: Mapped[str] = mapped_column(String(120), nullable=False)
    fecha_inicio: Mapped[date | None] = mapped_column(Date, default=None)
    fecha_fin: Mapped[date | None] = mapped_column(Date, default=None)
    presupuesto_clp: Mapped[int] = mapped_column(Integer, default=0)
    requiere_evidencia: Mapped[bool] = mapped_column(Boolean, default=False)

    def __repr__(self) -> str:
        return f"AccionPme(nombre={self.nombre!r})"


class PlanLocal(ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base):
    """Plan local de un año escolar (T2.4)."""

    __tablename__ = "plan_local"
    __table_args__ = (
        UniqueConstraint("establecimiento_id", "anio_escolar_id", "nombre"),
    )

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, default="")

    def __repr__(self) -> str:
        return f"PlanLocal(nombre={self.nombre!r})"


class ReunionGestion(ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base):
    """Reunión de gestión de un plan local, con enlace opcional de asistencia."""

    __tablename__ = "reunion_gestion"
    __table_args__ = (UniqueConstraint("sesion_publica_id"),)

    plan_local_id: Mapped[str] = mapped_column(
        ForeignKey("plan_local.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, default="")
    sesion_publica_id: Mapped[str | None] = mapped_column(
        ForeignKey("sesion_publica.id", ondelete="SET NULL"),
        default=None,
        index=True,
    )

    def __repr__(self) -> str:
        return f"ReunionGestion(titulo={self.titulo!r})"


class AcuerdoReunion(
    ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base
):
    """Acuerdo o decisión registrada en una reunión de gestión."""

    __tablename__ = "acuerdo_reunion"

    reunion_id: Mapped[str] = mapped_column(
        ForeignKey("reunion_gestion.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    texto: Mapped[str] = mapped_column(Text, nullable=False)
    responsable: Mapped[str | None] = mapped_column(String(120), default=None)
    fecha_compromiso: Mapped[date | None] = mapped_column(Date, default=None)
