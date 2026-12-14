"""Sesiones de acceso público y sus registros (F1.6)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from prismapme.domain.accesos import TipoAcceso
from prismapme.infrastructure.db.base import (
    Base,
    ConAlcanceDeEstablecimiento,
    ConIdentificador,
    ConMarcasDeTiempo,
)


class SesionPublica(ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base):
    """Actividad abierta por un enlace: salida, reunión o entrevista.

    El enlace es reutilizable por muchas personas y vence en una hora fija
    (absoluta). No se cierra por inactividad.
    """

    __tablename__ = "sesion_publica"

    anio_escolar_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    tipo: Mapped[TipoAcceso] = mapped_column(
        Enum(
            TipoAcceso,
            name="tipo_acceso",
            native_enum=False,
            length=20,
            validate_strings=True,
            create_constraint=True,
        ),
        nullable=False,
    )
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    creada_por_id: Mapped[str] = mapped_column(
        ForeignKey("usuario.id", ondelete="RESTRICT"), nullable=False
    )
    expira_en: Mapped[datetime] = mapped_column(nullable=False, index=True)
    cerrada_en: Mapped[datetime | None] = mapped_column(default=None)

    def __repr__(self) -> str:
        return f"SesionPublica(titulo={self.titulo!r}, tipo={self.tipo!r})"


class RegistroPublico(ConIdentificador, Base):
    """Asistencia o firma registrada por una persona sin cuenta."""

    __tablename__ = "registro_publico"
    __table_args__ = (UniqueConstraint("sesion_id", "run"),)

    sesion_id: Mapped[str] = mapped_column(
        ForeignKey("sesion_publica.id", ondelete="CASCADE"), nullable=False, index=True
    )
    run: Mapped[str] = mapped_column(String(12), nullable=False)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    ip: Mapped[str | None] = mapped_column(String(45), default=None)
    user_agent: Mapped[str] = mapped_column(String(300), default="")
    creado_en: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))
