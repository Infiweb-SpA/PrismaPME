"""Talleres y salidas pedagógicas (T3.1)."""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Date,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from prismapme.domain.talleres import TipoTaller
from prismapme.domain.talleres.instrumentos import (
    EstadoVersion,
    TipoInstrumento,
)
from prismapme.infrastructure.db.base import (
    Base,
    ConAlcanceDeEstablecimiento,
    ConIdentificador,
    ConMarcasDeTiempo,
)


class Taller(ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base):
    """Taller o salida pedagógica de un año, vinculado a una acción PME."""

    __tablename__ = "taller"
    __table_args__ = (UniqueConstraint("sesion_publica_id"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    accion_pme_id: Mapped[str] = mapped_column(
        ForeignKey("pme_accion.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    sesion_publica_id: Mapped[str | None] = mapped_column(
        ForeignKey("sesion_publica.id", ondelete="SET NULL"),
        default=None,
        index=True,
    )
    tipo: Mapped[TipoTaller] = mapped_column(
        Enum(
            TipoTaller,
            name="tipo_taller",
            native_enum=False,
            length=20,
            validate_strings=True,
            create_constraint=True,
        ),
        nullable=False,
    )
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, default="")
    fecha_inicio: Mapped[date | None] = mapped_column(Date, default=None)
    fecha_fin: Mapped[date | None] = mapped_column(Date, default=None)
    lugar: Mapped[str] = mapped_column(String(160), default="")
    responsable: Mapped[str] = mapped_column(String(120), default="")

    def __repr__(self) -> str:
        return f"Taller(nombre={self.nombre!r}, tipo={self.tipo!r})"


class Instrumento(ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base):
    """Checklist o rúbrica de un taller o salida (T3.2)."""

    __tablename__ = "instrumento"

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    taller_id: Mapped[str] = mapped_column(
        ForeignKey("taller.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    tipo: Mapped[TipoInstrumento] = mapped_column(
        Enum(
            TipoInstrumento,
            name="tipo_instrumento",
            native_enum=False,
            length=20,
            validate_strings=True,
            create_constraint=True,
        ),
        nullable=False,
    )
    descripcion: Mapped[str] = mapped_column(Text, default="")

    def __repr__(self) -> str:
        return f"Instrumento(nombre={self.nombre!r}, tipo={self.tipo!r})"


class InstrumentoVersion(
    ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base
):
    """Versión inmutable una vez que sale de BORRADOR."""

    __tablename__ = "instrumento_version"
    __table_args__ = (UniqueConstraint("instrumento_id", "numero"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    instrumento_id: Mapped[str] = mapped_column(
        ForeignKey("instrumento.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    numero: Mapped[int] = mapped_column(Integer, nullable=False)
    estado: Mapped[EstadoVersion] = mapped_column(
        Enum(
            EstadoVersion,
            name="estado_version",
            native_enum=False,
            length=20,
            validate_strings=True,
            create_constraint=True,
        ),
        default=EstadoVersion.BORRADOR,
        nullable=False,
    )
    enviada_en: Mapped[datetime | None] = mapped_column(default=None)
    enviada_por_id: Mapped[str | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), default=None, index=True
    )
    revisada_en: Mapped[datetime | None] = mapped_column(default=None)
    revisada_por_id: Mapped[str | None] = mapped_column(
        ForeignKey("usuario.id", ondelete="SET NULL"), default=None, index=True
    )
    observaciones: Mapped[str | None] = mapped_column(Text, default=None)

    def __repr__(self) -> str:
        return f"InstrumentoVersion(numero={self.numero!r}, estado={self.estado!r})"


class CriterioInstrumento(ConIdentificador, ConAlcanceDeEstablecimiento, Base):
    __tablename__ = "criterio_instrumento"

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    version_id: Mapped[str] = mapped_column(
        ForeignKey("instrumento_version.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    orden: Mapped[int] = mapped_column(Integer, nullable=False)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, default="")
    puntaje_maximo: Mapped[int] = mapped_column(Integer, nullable=False)


class NivelCriterio(ConIdentificador, ConAlcanceDeEstablecimiento, Base):
    __tablename__ = "nivel_criterio"
    __table_args__ = (UniqueConstraint("criterio_id", "orden"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    criterio_id: Mapped[str] = mapped_column(
        ForeignKey("criterio_instrumento.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    orden: Mapped[int] = mapped_column(Integer, nullable=False)
    nombre: Mapped[str] = mapped_column(String(80), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, default="")
    puntaje: Mapped[int] = mapped_column(Integer, nullable=False)


class Evaluacion(ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base):
    """Evaluación de un taller con una versión validada de su instrumento."""

    __tablename__ = "evaluacion"
    __table_args__ = (UniqueConstraint("taller_id", "version_id"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    taller_id: Mapped[str] = mapped_column(
        ForeignKey("taller.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    version_id: Mapped[str] = mapped_column(
        ForeignKey("instrumento_version.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    fecha: Mapped[date | None] = mapped_column(Date, default=None)


class EvaluacionEstudiante(
    ConIdentificador, ConAlcanceDeEstablecimiento, ConMarcasDeTiempo, Base
):
    """Resultado de un estudiante en una evaluación, con % de logro."""

    __tablename__ = "evaluacion_estudiante"
    __table_args__ = (UniqueConstraint("evaluacion_id", "estudiante_id"),)

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    evaluacion_id: Mapped[str] = mapped_column(
        ForeignKey("evaluacion.id", ondelete="CASCADE"), nullable=False, index=True
    )
    estudiante_id: Mapped[str] = mapped_column(
        ForeignKey("estudiante.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    puntaje_total: Mapped[int] = mapped_column(Integer, nullable=False)
    puntaje_maximo: Mapped[int] = mapped_column(Integer, nullable=False)
    porcentaje_logro: Mapped[float] = mapped_column(Float, nullable=False)


class ResultadoCriterio(ConAlcanceDeEstablecimiento, ConIdentificador, Base):
    __tablename__ = "resultado_criterio"
    __table_args__ = (
        UniqueConstraint("evaluacion_estudiante_id", "criterio_id"),
    )

    anio_escolar_id: Mapped[str] = mapped_column(
        ForeignKey("anio_escolar.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    evaluacion_estudiante_id: Mapped[str] = mapped_column(
        ForeignKey("evaluacion_estudiante.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    criterio_id: Mapped[str] = mapped_column(
        ForeignKey("criterio_instrumento.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    nivel_id: Mapped[str | None] = mapped_column(
        ForeignKey("nivel_criterio.id", ondelete="RESTRICT"),
        default=None,
        index=True,
    )
    puntaje: Mapped[int] = mapped_column(Integer, nullable=False)
