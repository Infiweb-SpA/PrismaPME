from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.core_auth import Usuario

if TYPE_CHECKING:
    from app.models.pme import ReunionPlanLocal


class ReunionAsistente(Base):
    __tablename__ = "reunion_asistentes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reunion_id: Mapped[int] = mapped_column(
        ForeignKey("reuniones_plan_local.id", ondelete="CASCADE"), nullable=False, index=True
    )
    usuario_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True
    )
    nombre_externo: Mapped[str | None] = mapped_column(String(200), nullable=True)
    cargo: Mapped[str | None] = mapped_column(String(120), nullable=True)
    firmo_asistencia: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    fecha_firma: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    reunion: Mapped["ReunionPlanLocal"] = relationship("ReunionPlanLocal", back_populates="asistentes")
    usuario: Mapped[Usuario | None] = relationship("Usuario")

    @property
    def nombre(self) -> str:
        if self.usuario is not None:
            return self.usuario.nombre
        return self.nombre_externo or "Sin nombre"
