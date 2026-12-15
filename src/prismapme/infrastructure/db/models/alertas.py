"""Reglas de alerta configurables por año (T5.0)."""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Enum,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from prismapme.domain.alertas import (
    DestinatarioAlerta,
    OperadorAlerta,
    TipoAlerta,
)
from prismapme.infrastructure.db.base import (
    Base,
    ConAlcanceDeEstablecimiento,
    ConIdentificador,
    ConMarcasDeTiempo,
)


class ReglaAlerta(
    ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base
):
    """Regla de alerta activada por año escolar y establecimiento."""

    __tablename__ = "regla_alerta"
    __table_args__ = (UniqueConstraint("anio_escolar_id", "nombre"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    nombre: Mapped[str] = mapped_column(String(160), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, default="")
    tipo: Mapped[TipoAlerta] = mapped_column(
        Enum(
            TipoAlerta,
            name="tipo_alerta",
            native_enum=False,
            length=25,
            validate_strings=True,
            create_constraint=True,
        ),
        nullable=False,
    )
    operador: Mapped[OperadorAlerta] = mapped_column(
        Enum(
            OperadorAlerta,
            name="operador_alerta",
            native_enum=False,
            length=20,
            validate_strings=True,
            create_constraint=True,
        ),
        nullable=False,
    )
    umbral: Mapped[float] = mapped_column(Float, nullable=False)
    destinatario: Mapped[DestinatarioAlerta] = mapped_column(
        Enum(
            DestinatarioAlerta,
            name="destinatario_alerta",
            native_enum=False,
            length=20,
            validate_strings=True,
            create_constraint=True,
        ),
        nullable=False,
    )
    activa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:
        return (
            f"ReglaAlerta(nombre={self.nombre!r}, tipo={self.tipo!r}, "
            f"activa={self.activa!r})"
        )
