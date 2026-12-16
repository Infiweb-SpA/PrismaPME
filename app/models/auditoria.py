from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AuditoriaEvento(Base):
    """Registro de accesos y acciones realizadas por usuarios del sistema."""

    __tablename__ = "auditoria_eventos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    usuario_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True
    )
    usuario_nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    usuario_email: Mapped[str | None] = mapped_column(String(200), nullable=True)
    establecimiento_id: Mapped[int | None] = mapped_column(
        ForeignKey("establecimientos.id", ondelete="SET NULL"), nullable=True, index=True
    )
    establecimiento_nombre: Mapped[str | None] = mapped_column(String(200), nullable=True)
    modulo_codigo: Mapped[str | None] = mapped_column(String(40), nullable=True)
    modulo_nombre: Mapped[str | None] = mapped_column(String(120), nullable=True)
    nivel_permiso: Mapped[int | None] = mapped_column(Integer, nullable=True)
    accion: Mapped[str] = mapped_column(String(40), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(String(500), nullable=True)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False, index=True)
