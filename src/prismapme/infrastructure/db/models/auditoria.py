"""Registro de auditoría append-only (F1.4).

Sin `actualizado_en` ni borrado lógico: una fila de auditoría no se modifica.
La migración `0004` agrega además disparadores que abortan UPDATE y DELETE, así
que la garantía no depende de que el código se porte bien.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from prismapme.infrastructure.db.base import Base, ConIdentificador


class AuditLog(ConIdentificador, Base):
    __tablename__ = "audit_logs"

    usuario_id: Mapped[str | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), default=None, index=True
    )
    establecimiento_id: Mapped[str | None] = mapped_column(
        ForeignKey("establecimiento.id", ondelete="SET NULL"), default=None, index=True
    )
    anio_escolar_id: Mapped[str | None] = mapped_column(String(36), default=None)

    accion: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    entidad: Mapped[str] = mapped_column(String(60), nullable=False)
    entidad_id: Mapped[str | None] = mapped_column(String(36), default=None)
    detalle: Mapped[str] = mapped_column(Text, default="")

    ip: Mapped[str | None] = mapped_column(String(45), default=None)
    request_id: Mapped[str | None] = mapped_column(String(64), default=None)

    creado_en: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC), index=True
    )

    def __repr__(self) -> str:
        return f"AuditLog(accion={self.accion!r}, entidad={self.entidad!r})"
