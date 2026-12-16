from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.core_auth import AnioEscolar, Establecimiento
from app.models.nomina import Curso, Estudiante
from app.models.pme import CatalogoEstandar, DiaHito


class EscalaTramoLogro(Base):
    __tablename__ = "escala_tramos_logro"
    __table_args__ = (
        UniqueConstraint("establecimiento_id", "anio_escolar_id", "nombre", name="uq_escala_tramo_nombre"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    establecimiento_id: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    anio_escolar_id: Mapped[int] = mapped_column(
        ForeignKey("anios_escolares.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nombre: Mapped[str] = mapped_column(String(60), nullable=False)
    nota_min: Mapped[float] = mapped_column(Float, nullable=False)
    nota_max: Mapped[float] = mapped_column(Float, nullable=False)
    orden: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    establecimiento: Mapped[Establecimiento] = relationship("Establecimiento")
    anio_escolar: Mapped[AnioEscolar] = relationship("AnioEscolar")


class DiaEvaluacion(Base):
    __tablename__ = "dia_evaluaciones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    hito_id: Mapped[int] = mapped_column(ForeignKey("dia_hitos.id", ondelete="CASCADE"), nullable=False, index=True)
    curso_id: Mapped[int] = mapped_column(ForeignKey("cursos.id", ondelete="CASCADE"), nullable=False, index=True)
    area: Mapped[str] = mapped_column(String(20), nullable=False)
    asignatura_o_dimension: Mapped[str] = mapped_column(String(150), nullable=False)
    estandar_id: Mapped[int | None] = mapped_column(
        ForeignKey("catalogo_estandares.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    hito: Mapped[DiaHito] = relationship("DiaHito")
    curso: Mapped[Curso] = relationship("Curso")
    estandar: Mapped[CatalogoEstandar | None] = relationship("CatalogoEstandar")
    resultados: Mapped[list["DiaResultadoEstudiante"]] = relationship(
        back_populates="evaluacion", cascade="all, delete-orphan"
    )


class DiaResultadoEstudiante(Base):
    __tablename__ = "dia_resultados_estudiante"
    __table_args__ = (UniqueConstraint("evaluacion_id", "estudiante_id", name="uq_dia_resultado_estudiante"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evaluacion_id: Mapped[int] = mapped_column(
        ForeignKey("dia_evaluaciones.id", ondelete="CASCADE"), nullable=False, index=True
    )
    estudiante_id: Mapped[int] = mapped_column(
        ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    puntaje_o_nota: Mapped[float | None] = mapped_column(Float, nullable=True)
    porcentaje_logro: Mapped[float | None] = mapped_column(Float, nullable=True)
    tramo_clasificacion: Mapped[str | None] = mapped_column(String(60), nullable=True)
    habilidades_detalle_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    evaluacion: Mapped[DiaEvaluacion] = relationship(back_populates="resultados")
    estudiante: Mapped["Estudiante"] = relationship("Estudiante")
