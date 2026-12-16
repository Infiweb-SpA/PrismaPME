from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.core_auth import AnioEscolar, Establecimiento, Usuario


class Curso(Base):
    __tablename__ = "cursos"
    __table_args__ = (
        UniqueConstraint(
            "establecimiento_id",
            "anio_escolar_id",
            "codigo_curso",
            name="uq_curso_establecimiento_anio_codigo",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    establecimiento_id: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    anio_escolar_id: Mapped[int] = mapped_column(
        ForeignKey("anios_escolares.id", ondelete="CASCADE"), nullable=False, index=True
    )
    codigo_curso: Mapped[str] = mapped_column(String(50), nullable=False)
    nivel: Mapped[str] = mapped_column(String(100), nullable=False)
    letra: Mapped[str] = mapped_column(String(10), nullable=False)
    profesor_jefe_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    establecimiento: Mapped[Establecimiento] = relationship("Establecimiento")
    anio_escolar: Mapped[AnioEscolar] = relationship("AnioEscolar")
    profesor_jefe: Mapped[Usuario | None] = relationship("Usuario")


class Estudiante(Base):
    __tablename__ = "estudiantes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    nombres: Mapped[str] = mapped_column(String(200), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(200), nullable=False)
    fecha_nacimiento: Mapped[date | None] = mapped_column(Date, nullable=True)
    estado_matricula: Mapped[str] = mapped_column(String(40), default="REGULAR", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class Matricula(Base):
    __tablename__ = "matriculas"
    __table_args__ = (UniqueConstraint("estudiante_id", "anio_escolar_id", name="uq_matricula_estudiante_anio"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    estudiante_id: Mapped[int] = mapped_column(
        ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    curso_id: Mapped[int] = mapped_column(ForeignKey("cursos.id", ondelete="CASCADE"), nullable=False, index=True)
    anio_escolar_id: Mapped[int] = mapped_column(
        ForeignKey("anios_escolares.id", ondelete="CASCADE"), nullable=False, index=True
    )
    numero_lista: Mapped[int | None] = mapped_column(Integer, nullable=True)
    es_prioritario_sep: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    es_preferente_sep: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    estudiante: Mapped[Estudiante] = relationship("Estudiante")
    curso: Mapped[Curso] = relationship("Curso")
    anio_escolar: Mapped[AnioEscolar] = relationship("AnioEscolar")


class Apoderado(Base):
    __tablename__ = "apoderados"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    nombres: Mapped[str] = mapped_column(String(200), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(200), nullable=False)
    telefono: Mapped[str | None] = mapped_column(String(50), nullable=True)
    email: Mapped[str | None] = mapped_column(String(200), nullable=True)


class EstudianteApoderado(Base):
    __tablename__ = "estudiante_apoderado"
    __table_args__ = (UniqueConstraint("estudiante_id", "apoderado_id", name="uq_estudiante_apoderado"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    estudiante_id: Mapped[int] = mapped_column(
        ForeignKey("estudiantes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    apoderado_id: Mapped[int] = mapped_column(
        ForeignKey("apoderados.id", ondelete="CASCADE"), nullable=False, index=True
    )
    parentesco: Mapped[str | None] = mapped_column(String(50), nullable=True)
    es_titular: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    estudiante: Mapped[Estudiante] = relationship("Estudiante")
    apoderado: Mapped[Apoderado] = relationship("Apoderado")


class LogImportacionAppoderado(Base):
    __tablename__ = "logs_importacion_appoderado"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False, index=True)
    usuario_id: Mapped[int | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True
    )
    usuario_nombre: Mapped[str | None] = mapped_column(String(200), nullable=True)
    establecimiento_id: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    anio_escolar_id: Mapped[int] = mapped_column(
        ForeignKey("anios_escolares.id", ondelete="CASCADE"), nullable=False, index=True
    )
    archivo: Mapped[str] = mapped_column(String(255), nullable=False)
    filas: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    registros_nuevos: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    registros_actualizados: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    errores: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    detalle_errores: Mapped[str | None] = mapped_column(Text, nullable=True)

    establecimiento: Mapped[Establecimiento] = relationship("Establecimiento")
    anio_escolar: Mapped[AnioEscolar] = relationship("AnioEscolar")
