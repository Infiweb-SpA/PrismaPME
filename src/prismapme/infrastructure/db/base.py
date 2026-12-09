"""Base declarativa y mixins compartidos por todos los modelos.

Convención de nombres explícita: sin ella, SQLite y Postgres generan nombres
de restricción distintos y las migraciones se vuelven irreversibles.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import ForeignKey, MetaData, String
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column

from prismapme.infrastructure.db.types import FechaHoraUTC, nuevo_id

CONVENCION_NOMBRES = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENCION_NOMBRES)
    type_annotation_map = {datetime: FechaHoraUTC()}


class ConIdentificador:
    """Clave primaria UUIDv7 en texto (ADR-003)."""

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=nuevo_id)


class ConMarcasDeTiempo:
    """Auditoría mínima de creación y modificación, siempre en UTC."""

    creado_en: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))
    actualizado_en: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class ConAlcanceDeEstablecimiento:
    """Marca una entidad como sujeta al alcance por establecimiento (ADR-001).

    El repositorio base detecta la columna ``establecimiento_id`` y exige un
    alcance explícito para consultar. Una entidad sin esta columna se considera
    global (por ejemplo, ``Establecimiento`` misma).

    La columna se declara con ``declared_attr`` porque un ``ForeignKey`` dentro
    de una mezcla no se copia a la tabla destino cuando se escribe como
    ``mapped_column`` normal.
    """

    @declared_attr
    def establecimiento_id(cls) -> Mapped[str]:
        return mapped_column(
            ForeignKey("establecimiento.id", ondelete="RESTRICT"),
            nullable=False,
            index=True,
        )
