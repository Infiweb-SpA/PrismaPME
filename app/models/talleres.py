from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.core_auth import AnioEscolar, Establecimiento
from app.models.nomina import Estudiante
from app.models.pme import TallerSalida


class InstrumentoEvaluacion(Base):
    __tablename__ = "instrumentos_evaluacion"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    establecimiento_id: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    anio_escolar_id: Mapped[int] = mapped_column(
        ForeignKey("anios_escolares.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    tipo: Mapped[str] = mapped_column(String(30), default="RUBRICA", nullable=False)
    habilidades: Mapped[str | None] = mapped_column(Text, nullable=True)
    estado_validacion: Mapped[str] = mapped_column(String(20), default="BORRADOR", nullable=False)
    retroalimentacion_utp: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    establecimiento: Mapped[Establecimiento] = relationship("Establecimiento")
    anio_escolar: Mapped[AnioEscolar] = relationship("AnioEscolar")


class PresupuestoAsignado(Base):
    """Monto total asignado al establecimiento/año (ingreso manual en el Inicio)."""

    __tablename__ = "presupuestos_asignados"
    __table_args__ = (UniqueConstraint("establecimiento_id", "anio_escolar_id", name="uq_presupuesto_contexto"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    establecimiento_id: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    anio_escolar_id: Mapped[int] = mapped_column(
        ForeignKey("anios_escolares.id", ondelete="CASCADE"), nullable=False, index=True
    )
    monto_total: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    establecimiento: Mapped[Establecimiento] = relationship("Establecimiento")
    anio_escolar: Mapped[AnioEscolar] = relationship("AnioEscolar")


class TallerResultado(Base):
    __tablename__ = "taller_resultados"
    __table_args__ = (UniqueConstraint("taller_id", "instrumento_id", "estudiante_id", name="uq_taller_resultado"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    taller_id: Mapped[int] = mapped_column(
        ForeignKey("talleres_salidas.id", ondelete="CASCADE"), nullable=False, index=True
    )
    instrumento_id: Mapped[int] = mapped_column(
        ForeignKey("instrumentos_evaluacion.id", ondelete="CASCADE"), nullable=False, index=True
    )
    estudiante_id: Mapped[int] = mapped_column(
        ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nota: Mapped[float | None] = mapped_column(Float, nullable=True)
    nivel_logro: Mapped[str | None] = mapped_column(String(60), nullable=True)
    habilidades_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    asistencia: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    taller: Mapped[TallerSalida] = relationship("TallerSalida")
    instrumento: Mapped[InstrumentoEvaluacion] = relationship("InstrumentoEvaluacion")
    estudiante: Mapped[Estudiante] = relationship("Estudiante")
