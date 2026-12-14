"""Catálogo global de estándares indicativos (T2.1).

Es un catálogo de referencia global (como roles y permisos): no depende de
establecimiento ni de año. Cada estándar guarda su fuente y la página del PDF
oficial para que su trazabilidad sea comprobable.
"""

from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from prismapme.infrastructure.db.base import Base, ConIdentificador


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
