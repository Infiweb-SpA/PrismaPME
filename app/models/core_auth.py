import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class EstadoAnio(enum.StrEnum):
    PLANIFICACION = "PLANIFICACION"
    ACTIVO = "ACTIVO"
    CERRADO = "CERRADO"


class Establecimiento(Base):
    __tablename__ = "establecimientos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rbd: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    rut_base: Mapped[str | None] = mapped_column(String(20), nullable=True)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    sostenedor: Mapped[str | None] = mapped_column(String(200), nullable=True)
    estado: Mapped[str] = mapped_column(String(20), default="ACTIVO", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    anios: Mapped[list["AnioEscolar"]] = relationship(back_populates="establecimiento", cascade="all, delete-orphan")


class AnioEscolar(Base):
    __tablename__ = "anios_escolares"
    __table_args__ = (UniqueConstraint("establecimiento_id", "anio", name="uq_anio_establecimiento"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    establecimiento_id: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    anio: Mapped[int] = mapped_column(Integer, nullable=False)
    estado: Mapped[EstadoAnio] = mapped_column(Enum(EstadoAnio), default=EstadoAnio.PLANIFICACION, nullable=False)
    duracion_ciclo_pme: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    establecimiento: Mapped[Establecimiento] = relationship(back_populates="anios")


class ModuloSistema(Base):
    __tablename__ = "modulos_sistema"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    nombre_visible: Mapped[str] = mapped_column(String(120), nullable=False)
    ruta_base: Mapped[str] = mapped_column(String(120), nullable=False)
    orden: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Rol(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(String(500), nullable=True)
    es_super_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    es_predefinido: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    permisos: Mapped[list["RolModuloPermiso"]] = relationship(back_populates="rol", cascade="all, delete-orphan")


class RolModuloPermiso(Base):
    __tablename__ = "rol_modulo_permisos"
    __table_args__ = (
        UniqueConstraint(
            "rol_id",
            "establecimiento_id",
            "modulo_id",
            name="uq_rol_establecimiento_modulo",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rol_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"), nullable=False, index=True)
    establecimiento_id: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    modulo_id: Mapped[int] = mapped_column(
        ForeignKey("modulos_sistema.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nivel: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    rol: Mapped[Rol] = relationship(back_populates="permisos")
    modulo: Mapped[ModuloSistema] = relationship()


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(200), unique=True, nullable=False, index=True)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(500), nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    asignaciones: Mapped[list["UsuarioEstablecimientoRol"]] = relationship(
        back_populates="usuario", cascade="all, delete-orphan"
    )


class UsuarioEstablecimientoRol(Base):
    __tablename__ = "usuario_establecimiento_rol"
    __table_args__ = (UniqueConstraint("usuario_id", "establecimiento_id", name="uq_usuario_establecimiento"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    establecimiento_id: Mapped[int] = mapped_column(
        ForeignKey("establecimientos.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rol_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False, index=True)

    usuario: Mapped[Usuario] = relationship(back_populates="asignaciones")
    establecimiento: Mapped[Establecimiento] = relationship()
    rol: Mapped[Rol] = relationship()
