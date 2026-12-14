"""Evidencia de firma append-only (F1.7, ADR-005).

Cada firma deja un registro inmutable con la huella SHA-256 del acto, el
timestamp UTC, la IP, el dispositivo, el método y el hash del token usado. La
migración `0006` agrega disparadores que abortan UPDATE y DELETE: la garantía no
depende de que el código se porte bien.

El token en claro nunca llega aquí: se guarda su SHA-256, igual que en
``sesion_publica``.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from prismapme.domain.firmas import MetodoFirma
from prismapme.infrastructure.db.base import Base, ConIdentificador


class EvidenciaFirma(ConIdentificador, Base):
    """Prueba interna de una firma. Sin ``actualizado_en``: no se modifica."""

    __tablename__ = "evidencia_firma"

    registro_publico_id: Mapped[str] = mapped_column(
        ForeignKey("registro_publico.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    sesion_publica_id: Mapped[str] = mapped_column(
        ForeignKey("sesion_publica.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    establecimiento_id: Mapped[str] = mapped_column(
        ForeignKey("establecimiento.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    anio_escolar_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)

    run: Mapped[str] = mapped_column(String(12), nullable=False)
    metodo: Mapped[MetodoFirma] = mapped_column(
        Enum(
            MetodoFirma,
            name="metodo_firma",
            native_enum=False,
            length=20,
            validate_strings=True,
            create_constraint=True,
        ),
        nullable=False,
    )
    version_huella: Mapped[str] = mapped_column(String(10), nullable=False)
    hash_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    ip: Mapped[str | None] = mapped_column(String(45), default=None)
    dispositivo: Mapped[str] = mapped_column(String(300), default="")
    firmado_en: Mapped[datetime] = mapped_column(index=True)

    def __repr__(self) -> str:
        return f"EvidenciaFirma(hash={self.hash_sha256[:12]!r}, metodo={self.metodo!r})"
