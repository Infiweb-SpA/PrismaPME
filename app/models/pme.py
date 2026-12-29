from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.core_auth import AnioEscolar, Establecimiento, Usuario
from app.models.nomina import Curso

if TYPE_CHECKING:
    from app.models.planes_locales import ReunionAsistente

pme_accion_buena_practica = Table(
    "pme_accion_buena_practica",
    Base.metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("pme_accion_id", ForeignKey("pme_acciones.id", ondelete="CASCADE"), nullable=False, index=True),
    Column(
        "buena_practica_id", ForeignKey("catalogo_buenas_practicas.id", ondelete="CASCADE"), nullable=False, index=True
    ),
    UniqueConstraint("pme_accion_id", "buena_practica_id", name="uq_pme_accion_bp"),
)

pme_estandar_dia_hito = Table(
    "pme_estandar_dia_hito",
    Base.metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column(
        "estandar_seleccionado_id",
        ForeignKey("pme_estandares_seleccionados.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("dia_hito_id", ForeignKey("dia_hitos.id", ondelete="CASCADE"), nullable=False, index=True),
    UniqueConstraint("estandar_seleccionado_id", "dia_hito_id", name="uq_pme_estandar_dia_hito"),
)


class CatalogoEstandar(Base):
    __tablename__ = "catalogo_estandares"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(10), unique=True, nullable=False, index=True)
    dimension: Mapped[str] = mapped_column(String(120), nullable=False)
    subdimension: Mapped[str] = mapped_column(String(150), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    pagina_pdf: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rubrica_niveles: Mapped[str | None] = mapped_column(Text, nullable=True)


class CatalogoBuenaPractica(Base):
    __tablename__ = "catalogo_buenas_practicas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    capitulo_dimension: Mapped[str] = mapped_column(String(150), nullable=False)
    titulo: Mapped[str] = mapped_column(String(250), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    indicadores_observacion: Mapped[str | None] = mapped_column(Text, nullable=True)


class DiaHito(Base):
    __tablename__ = "dia_hitos"
    __table_args__ = (
        UniqueConstraint(
            "establecimiento_id",
            "anio_escolar_id",
            "numero_hito",
            name="uq_dia_hito_contexto",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    establecimiento_id: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    anio_escolar_id: Mapped[int] = mapped_column(
        ForeignKey("anios_escolares.id", ondelete="CASCADE"), nullable=False, index=True
    )
    numero_hito: Mapped[int] = mapped_column(Integer, nullable=False)
    nombre: Mapped[str] = mapped_column(String(80), nullable=False)
    fecha_inicio: Mapped[date | None] = mapped_column(Date, nullable=True)
    fecha_cierre: Mapped[date | None] = mapped_column(Date, nullable=True)

    establecimiento: Mapped[Establecimiento] = relationship("Establecimiento")
    anio_escolar: Mapped[AnioEscolar] = relationship("AnioEscolar")


class PmeEstandarSeleccionado(Base):
    __tablename__ = "pme_estandares_seleccionados"
    __table_args__ = (
        UniqueConstraint(
            "establecimiento_id",
            "anio_escolar_id",
            "estandar_id",
            name="uq_pme_estandar_seleccionado",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    establecimiento_id: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    anio_escolar_id: Mapped[int] = mapped_column(
        ForeignKey("anios_escolares.id", ondelete="CASCADE"), nullable=False, index=True
    )
    anio_ciclo_pme: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    estandar_id: Mapped[int] = mapped_column(
        ForeignKey("catalogo_estandares.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    meta_anual: Mapped[str | None] = mapped_column(Text, nullable=True)
    nivel_logro_inicial: Mapped[str | None] = mapped_column(String(60), nullable=True)
    nivel_logro_final: Mapped[str | None] = mapped_column(String(60), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    establecimiento: Mapped[Establecimiento] = relationship("Establecimiento")
    anio_escolar: Mapped[AnioEscolar] = relationship("AnioEscolar")
    estandar: Mapped[CatalogoEstandar] = relationship("CatalogoEstandar")
    acciones: Mapped[list["PmeAccion"]] = relationship(
        back_populates="estandar_seleccionado", cascade="all, delete-orphan"
    )
    hitos_dia: Mapped[list[DiaHito]] = relationship("DiaHito", secondary=pme_estandar_dia_hito)


class PmeAccion(Base):
    __tablename__ = "pme_acciones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    estandar_seleccionado_id: Mapped[int] = mapped_column(
        ForeignKey("pme_estandares_seleccionados.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    responsable_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True
    )
    fecha_inicio: Mapped[date | None] = mapped_column(Date, nullable=True)
    fecha_termino: Mapped[date | None] = mapped_column(Date, nullable=True)
    financiamiento_sep: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    monto_estimado: Mapped[int | None] = mapped_column(Integer, nullable=True)
    estado: Mapped[str] = mapped_column(String(30), default="EN_PREPARACION", nullable=False)
    # None = sin definir; True = requiere talleres/salidas; False = no aplica (solo funcionarios/plan local).
    tiene_talleres_salidas: Mapped[bool | None] = mapped_column(Boolean, default=None, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    estandar_seleccionado: Mapped[PmeEstandarSeleccionado] = relationship(back_populates="acciones")
    responsable: Mapped[Usuario | None] = relationship("Usuario")
    buenas_practicas: Mapped[list[CatalogoBuenaPractica]] = relationship(
        "CatalogoBuenaPractica",
        secondary=pme_accion_buena_practica,
    )
    talleres: Mapped[list["TallerSalida"]] = relationship(back_populates="accion", cascade="all, delete-orphan")
    planes_locales: Mapped[list["PlanLocal"]] = relationship(back_populates="accion")


class TallerSalida(Base):
    __tablename__ = "talleres_salidas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pme_accion_id: Mapped[int] = mapped_column(
        ForeignKey("pme_acciones.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tipo: Mapped[str] = mapped_column(String(30), default="TALLER", nullable=False)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    curso_id: Mapped[int | None] = mapped_column(
        ForeignKey("cursos.id", ondelete="SET NULL"), nullable=True, index=True
    )
    docente_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True
    )
    fecha_inicio: Mapped[date | None] = mapped_column(Date, nullable=True)
    fecha_termino: Mapped[date | None] = mapped_column(Date, nullable=True)
    presupuesto_asignado: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # ESTUDIANTES | DOCENTES | OTROS (None = sin definir, talleres legados).
    publico_objetivo: Mapped[str | None] = mapped_column(String(30), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    accion: Mapped[PmeAccion] = relationship(back_populates="talleres")
    curso: Mapped[Curso | None] = relationship("Curso")
    docente: Mapped[Usuario | None] = relationship("Usuario")
    gastos: Mapped[list["TallerGasto"]] = relationship(
        back_populates="taller", cascade="all, delete-orphan", order_by="TallerGasto.id"
    )


class TallerGasto(Base):
    __tablename__ = "talleres_gastos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    taller_id: Mapped[int] = mapped_column(
        ForeignKey("talleres_salidas.id", ondelete="CASCADE"), nullable=False, index=True
    )
    concepto: Mapped[str] = mapped_column(String(200), nullable=False)
    monto: Mapped[int] = mapped_column(Integer, nullable=False)
    fecha: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    taller: Mapped[TallerSalida] = relationship(back_populates="gastos")


class PlanLocal(Base):
    __tablename__ = "planes_locales"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    establecimiento_id: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    anio_escolar_id: Mapped[int] = mapped_column(
        ForeignKey("anios_escolares.id", ondelete="CASCADE"), nullable=False, index=True
    )
    pme_accion_id: Mapped[int | None] = mapped_column(
        ForeignKey("pme_acciones.id", ondelete="SET NULL"), nullable=True, index=True
    )
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    vinculo_plan_estrategico: Mapped[str | None] = mapped_column(String(250), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    accion: Mapped[PmeAccion | None] = relationship(back_populates="planes_locales")
    reuniones: Mapped[list["ReunionPlanLocal"]] = relationship(back_populates="plan", cascade="all, delete-orphan")


class ReunionPlanLocal(Base):
    __tablename__ = "reuniones_plan_local"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_local_id: Mapped[int] = mapped_column(
        ForeignKey("planes_locales.id", ondelete="CASCADE"), nullable=False, index=True
    )
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    hora_inicio: Mapped[str | None] = mapped_column(String(5), nullable=True)
    hora_termino: Mapped[str | None] = mapped_column(String(5), nullable=True)
    lugar: Mapped[str | None] = mapped_column(String(200), nullable=True)
    temario: Mapped[str | None] = mapped_column(Text, nullable=True)
    acuerdos: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    plan: Mapped[PlanLocal] = relationship(back_populates="reuniones")
    asistentes: Mapped[list["ReunionAsistente"]] = relationship(
        back_populates="reunion", cascade="all, delete-orphan", order_by="ReunionAsistente.id"
    )
