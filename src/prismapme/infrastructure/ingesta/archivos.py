"""Lectura de tablas CSV/XLSX a filas de texto.

No conoce el dominio: devuelve cabeceras y filas como texto limpio. El límite
de tamaño y de filas protege la memoria del proceso ante archivos enormes.
"""

from __future__ import annotations

import csv
import io
from datetime import date, datetime

from openpyxl import load_workbook

from prismapme.errores import DatosInvalidos

MAXIMO_BYTES = 5 * 1024 * 1024
MAXIMO_FILAS = 5000


def _limpiar_cabecera(valor: object) -> str:
    return " ".join(str(valor or "").replace("\ufeff", "").split())


def _texto_celda(valor: object) -> str:
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, float):
        if valor.is_integer():
            return str(int(valor))
        return str(valor)
    if isinstance(valor, (datetime, date)):
        return valor.isoformat()
    return str(valor).strip()


def _construir_tabla(filas: list[list[object]]) -> tuple[list[str], list[dict[str, str]]]:
    filas_limpias = [
        [_texto_celda(celda) for celda in fila]
        for fila in filas
        if any(_texto_celda(celda) != "" for celda in fila)
    ]
    if not filas_limpias:
        raise DatosInvalidos("El archivo está vacío.")

    cabeceras = [_limpiar_cabecera(celda) for celda in filas_limpias[0]]
    if any(cabecera == "" for cabecera in cabeceras):
        raise DatosInvalidos("El archivo tiene una columna sin nombre en la cabecera.")
    if len(set(cabecera.casefold() for cabecera in cabeceras)) != len(cabeceras):
        raise DatosInvalidos("El archivo tiene columnas repetidas en la cabecera.")

    datos: list[dict[str, str]] = []
    for fila in filas_limpias[1:]:
        if len(datos) >= MAXIMO_FILAS:
            raise DatosInvalidos(
                f"El archivo supera el máximo de {MAXIMO_FILAS} filas."
            )
        datos.append(
            {
                cabecera: (fila[indice] if indice < len(fila) else "")
                for indice, cabecera in enumerate(cabeceras)
            }
        )

    if not datos:
        raise DatosInvalidos("El archivo no tiene filas de datos.")

    return cabeceras, datos


def _leer_csv(contenido: bytes) -> tuple[list[str], list[dict[str, str]]]:
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            texto = contenido.decode("latin-1")
        except UnicodeDecodeError as error:
            raise DatosInvalidos("No se pudo leer el CSV: revisa la codificación.") from error

    if not texto.strip():
        raise DatosInvalidos("El archivo está vacío.")

    muestra = texto[:4096]
    delimitador = ","
    try:
        delimitador = csv.Sniffer().sniff(muestra, delimiters=";,\t").delimiter
    except csv.Error:
        delimitador = ";" if muestra.count(";") > muestra.count(",") else ","

    lector = csv.reader(io.StringIO(texto), delimiter=delimitador)
    return _construir_tabla([list(fila) for fila in lector])


def _leer_xlsx(contenido: bytes) -> tuple[list[str], list[dict[str, str]]]:
    try:
        libro = load_workbook(
            io.BytesIO(contenido), read_only=True, data_only=True
        )
    except Exception as error:  # openpyxl lanza varios tipos ante archivos corruptos
        raise DatosInvalidos(
            "No se pudo leer el XLSX: revisa que el archivo sea válido."
        ) from error

    try:
        hoja = libro.active
        if hoja is None:
            raise DatosInvalidos("El XLSX no tiene hojas.")
        filas = [list(fila) for fila in hoja.iter_rows(values_only=True)]
    finally:
        libro.close()
    return _construir_tabla(filas)


def leer_tabla(nombre_archivo: str, contenido: bytes) -> tuple[list[str], list[dict[str, str]]]:
    """Devuelve (cabeceras, filas) a partir de un CSV o XLSX."""
    if len(contenido) > MAXIMO_BYTES:
        raise DatosInvalidos("El archivo supera el máximo de 5 MB.")
    if not contenido:
        raise DatosInvalidos("El archivo está vacío.")

    extension = nombre_archivo.lower().rsplit(".", 1)[-1] if "." in nombre_archivo else ""
    if extension == "csv":
        return _leer_csv(contenido)
    if extension == "xlsx":
        return _leer_xlsx(contenido)
    raise DatosInvalidos("Formato no soportado. Usa un archivo .csv o .xlsx.")
