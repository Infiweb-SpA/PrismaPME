"""Respaldo y restauración de la base SQLite (ADR-010).

Dos reglas que no se negocian:

1. El respaldo se toma con la API de respaldo de SQLite, no copiando el archivo.
   Así se obtiene una imagen consistente aunque la aplicación esté escribiendo y
   haya un ``-wal`` pendiente.
2. Un respaldo sin verificación no es un respaldo. Se calcula SHA-256 y se corre
   ``PRAGMA integrity_check`` antes de darlo por bueno, y se vuelve a verificar
   antes de restaurar.
"""

from __future__ import annotations

import hashlib
import shutil
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.engine import make_url

EXTENSION = ".sqlite3"
SUFIJO_CHECKSUM = ".sha256"
SUFIJOS_LATERALES = ("-wal", "-shm")


class ErrorRespaldo(RuntimeError):
    """Falla controlada de respaldo o restauración."""


@dataclass(frozen=True)
class ResultadoRespaldo:
    ruta: Path
    checksum: str
    bytes: int
    tablas: tuple[str, ...]
    eliminados: tuple[Path, ...] = ()


def ruta_desde_url(url: str) -> Path:
    """Traduce una URL de SQLAlchemy a la ruta del archivo."""
    analizada = make_url(url)
    if analizada.drivername != "sqlite":
        raise ErrorRespaldo(
            f"Solo se respalda SQLite (ADR-010); la URL usa '{analizada.drivername}'."
        )
    if not analizada.database or analizada.database == ":memory:":
        raise ErrorRespaldo("Una base en memoria no se puede respaldar.")
    return Path(analizada.database).expanduser()


def checksum_de(ruta: Path) -> str:
    resumen = hashlib.sha256()
    with ruta.open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(1024 * 1024), b""):
            resumen.update(bloque)
    return resumen.hexdigest()


def _verificar_integridad(ruta: Path) -> None:
    try:
        # `closing` es obligatorio: en Windows el archivo queda bloqueado si la
        # conexión no se cierra, y cualquier reemplazo posterior falla.
        with closing(sqlite3.connect(str(ruta))) as conexion:
            resultado = conexion.execute("PRAGMA integrity_check").fetchone()
    except sqlite3.DatabaseError as error:
        raise ErrorRespaldo(
            f"No se pudo abrir {ruta.name} como base de datos: {error}"
        ) from error

    if not resultado or resultado[0] != "ok":
        raise ErrorRespaldo(f"Integridad dañada en {ruta.name}: {resultado}")


def tablas_de(ruta: Path) -> tuple[str, ...]:
    with closing(sqlite3.connect(str(ruta))) as conexion:
        filas = conexion.execute(
            "select name from sqlite_master "
            "where type = 'table' and name not like 'sqlite_%' "
            "order by name"
        ).fetchall()
    return tuple(fila[0] for fila in filas)


def _podar(carpeta: Path, prefijo: str, conservar: int) -> tuple[Path, ...]:
    candidatos = sorted(carpeta.glob(f"{prefijo}-*{EXTENSION}"))
    if conservar <= 0:
        sobrantes = candidatos
    elif len(candidatos) > conservar:
        sobrantes = candidatos[: len(candidatos) - conservar]
    else:
        sobrantes = []

    for archivo in sobrantes:
        archivo.unlink(missing_ok=True)
        _archivo_checksum(archivo).unlink(missing_ok=True)
    return tuple(sobrantes)


def _archivo_checksum(respaldo: Path) -> Path:
    return respaldo.with_name(respaldo.name + SUFIJO_CHECKSUM)


def respaldar(
    origen: Path,
    destino_dir: Path,
    *,
    conservar: int = 14,
    ahora: datetime | None = None,
) -> ResultadoRespaldo:
    """Crea un respaldo verificado y poda los antiguos."""
    if not origen.exists():
        raise ErrorRespaldo(f"No existe la base de datos: {origen}")

    destino_dir.mkdir(parents=True, exist_ok=True)
    momento = ahora or datetime.now(UTC)
    destino = destino_dir / f"{origen.stem}-{momento:%Y%m%d-%H%M%S}{EXTENSION}"
    temporal = destino.with_name(destino.name + ".tmp")

    try:
        with (
            closing(sqlite3.connect(str(origen))) as conexion_origen,
            closing(sqlite3.connect(str(temporal))) as conexion_destino,
        ):
            conexion_origen.backup(conexion_destino)
    except sqlite3.DatabaseError as error:
        temporal.unlink(missing_ok=True)
        raise ErrorRespaldo(f"No se pudo respaldar {origen.name}: {error}") from error

    temporal.replace(destino)

    _verificar_integridad(destino)
    checksum = checksum_de(destino)
    _archivo_checksum(destino).write_text(
        f"{checksum}  {destino.name}\n", encoding="utf-8"
    )

    eliminados = _podar(destino_dir, origen.stem, conservar) if conservar >= 0 else ()

    return ResultadoRespaldo(
        ruta=destino,
        checksum=checksum,
        bytes=destino.stat().st_size,
        tablas=tablas_de(destino),
        eliminados=eliminados,
    )


def verificar(respaldo: Path) -> str:
    """Valida checksum e integridad. Devuelve el checksum."""
    if not respaldo.exists():
        raise ErrorRespaldo(f"No existe el respaldo: {respaldo}")

    archivo = _archivo_checksum(respaldo)
    if not archivo.exists():
        raise ErrorRespaldo(f"Falta el checksum de {respaldo.name}; no se puede confiar en él.")

    esperado = archivo.read_text(encoding="utf-8").split()[0]
    real = checksum_de(respaldo)
    if esperado != real:
        raise ErrorRespaldo(
            f"El checksum de {respaldo.name} no coincide: el archivo está corrupto o fue alterado."
        )

    _verificar_integridad(respaldo)
    return real


def restaurar(respaldo: Path, destino: Path, *, forzar: bool = False) -> Path:
    """Restaura un respaldo verificado sobre ``destino``."""
    checksum = verificar(respaldo)

    if destino.exists() and not forzar:
        raise ErrorRespaldo(
            f"{destino} ya existe. Usa --forzar para sobrescribirlo "
            "(se pierden los datos actuales)."
        )

    destino.parent.mkdir(parents=True, exist_ok=True)

    # Un -wal viejo junto a la base restaurada corrompe la lectura.
    for sufijo in SUFIJOS_LATERALES:
        destino.with_name(destino.name + sufijo).unlink(missing_ok=True)

    temporal = destino.with_name(destino.name + ".restaurando")
    shutil.copy2(respaldo, temporal)
    temporal.replace(destino)

    if checksum_de(destino) != checksum:
        raise ErrorRespaldo("La copia restaurada no coincide con el respaldo.")

    _verificar_integridad(destino)
    return destino
