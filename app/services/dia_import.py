import csv
import io
import json
import re
import unicodedata
from dataclasses import dataclass, field

from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.models.dia import DiaEvaluacion, DiaResultadoEstudiante, EscalaTramoLogro
from app.models.nomina import Estudiante, Matricula
from app.services.appoderado_import import normalizar_run

COLUMNAS_PLANTILLA = ["run_estudiante", "puntaje_o_nota", "porcentaje_logro", "habilidades_detalle_json"]
ALIASES = {
    "run": "run_estudiante",
    "rut": "run_estudiante",
    "rut_estudiante": "run_estudiante",
    "nota": "puntaje_o_nota",
    "puntaje": "puntaje_o_nota",
    "porcentaje": "porcentaje_logro",
    "habilidades": "habilidades_detalle_json",
    "habilidades_detalle": "habilidades_detalle_json",
}


class ErrorArchivoDia(Exception):
    """Error estructural al leer el archivo de resultados DIA."""


@dataclass
class ResultadoImportacionDia:
    archivo: str
    filas: int
    nuevos: int = 0
    actualizados: int = 0
    errores: int = 0
    detalle_errores: list[str] = field(default_factory=list)


def _normalizar_header(valor: object) -> str:
    texto = str(valor or "")
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    texto = re.sub(r"[^a-z0-9]+", "_", texto.strip().lower()).strip("_")
    return ALIASES.get(texto, texto)


def _texto(valor: object) -> str:
    if valor is None:
        return ""
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor).strip()


def _parse_float(valor: object, campo: str) -> float | None:
    texto = _texto(valor).replace(",", ".")
    if not texto:
        return None
    try:
        return float(texto)
    except ValueError as exc:
        raise ValueError(f"{campo} debe ser numérico.") from exc


def _leer_csv(contenido: bytes) -> tuple[list[str], list[list[object]]]:
    texto = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            texto = contenido.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if texto is None:
        raise ErrorArchivoDia("No se pudo decodificar el archivo CSV.")
    muestra = "\n".join(texto.splitlines()[:5])
    delimitador = ";" if muestra.count(";") > muestra.count(",") else ","
    lector = csv.reader(io.StringIO(texto), delimiter=delimitador)
    filas = [list(fila) for fila in lector if any(str(celda).strip() != "" for celda in fila)]
    if not filas:
        raise ErrorArchivoDia("El archivo está vacío.")
    return [str(c) for c in filas[0]], [list(f) for f in filas[1:]]


def _leer_xlsx(contenido: bytes) -> tuple[list[str], list[list[object]]]:
    try:
        libro = load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001
        raise ErrorArchivoDia("No se pudo leer el archivo XLSX.") from exc
    try:
        filas: list[list[object]] = []
        for fila in libro.active.iter_rows(values_only=True):
            if any(celda is not None and str(celda).strip() != "" for celda in fila):
                filas.append(list(fila))
    finally:
        libro.close()
    if not filas:
        raise ErrorArchivoDia("El archivo está vacío.")
    return [str(c) if c is not None else "" for c in filas[0]], filas[1:]


def leer_archivo_dia(contenido: bytes, nombre_archivo: str) -> list[dict[str, object]]:
    if not contenido:
        raise ErrorArchivoDia("El archivo está vacío.")
    nombre = (nombre_archivo or "").lower()
    if nombre.endswith(".csv"):
        encabezados, filas = _leer_csv(contenido)
    elif nombre.endswith(".xlsx"):
        encabezados, filas = _leer_xlsx(contenido)
    else:
        raise ErrorArchivoDia("Formato no soportado. Suba un archivo CSV o XLSX.")
    mapa = [_normalizar_header(c) for c in encabezados]
    if "run_estudiante" not in mapa:
        raise ErrorArchivoDia("Falta la columna obligatoria run_estudiante.")
    return [{clave: (fila[idx] if idx < len(fila) else None) for idx, clave in enumerate(mapa)} for fila in filas]


def clasificar_nota(nota: float | None, tramos: list[EscalaTramoLogro]) -> str | None:
    if nota is None:
        return None
    for tramo in tramos:
        if tramo.nombre == "No realizado":
            continue
        if tramo.nota_min <= nota <= tramo.nota_max:
            return tramo.nombre
    return None


def tramo_para_resultado(
    puntaje_o_nota: float | None, porcentaje_logro: float | None, tramos: list[EscalaTramoLogro]
) -> str | None:
    if puntaje_o_nota is not None and 1.0 <= puntaje_o_nota <= 7.0:
        return clasificar_nota(puntaje_o_nota, tramos)
    if porcentaje_logro is not None:
        equivalencia = 1.0 + (porcentaje_logro / 100.0) * 6.0
        return clasificar_nota(round(equivalencia, 2), tramos)
    return None


def generar_plantilla_csv() -> str:
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(COLUMNAS_PLANTILLA)
    escritor.writerow(["12345678-5", "4.5", "65", '{"comprension": "logrado"}'])
    return salida.getvalue()


def importar_resultados_dia(
    db: Session,
    *,
    archivo_nombre: str,
    contenido: bytes,
    evaluacion: DiaEvaluacion,
    tramos: list[EscalaTramoLogro],
) -> ResultadoImportacionDia:
    try:
        filas = leer_archivo_dia(contenido, archivo_nombre)
    except ErrorArchivoDia as exc:
        return ResultadoImportacionDia(
            archivo=archivo_nombre,
            filas=0,
            errores=1,
            detalle_errores=[str(exc)],
        )

    alumnos_por_run = {
        estudiante.run: estudiante
        for estudiante in (
            db.query(Estudiante)
            .join(Matricula, Matricula.estudiante_id == Estudiante.id)
            .filter(Matricula.curso_id == evaluacion.curso_id)
            .all()
        )
    }
    validas: list[tuple[Estudiante, float | None, float | None, str | None]] = []
    errores: list[str] = []
    vistos: set[str] = set()
    for indice, fila in enumerate(filas, start=2):
        mensajes: list[str] = []
        run_valido: str | None = None
        try:
            run_valido = normalizar_run(fila.get("run_estudiante"))
        except ValueError as exc:
            mensajes.append(f"Fila {indice}: {exc}")
        estudiante = alumnos_por_run.get(run_valido) if run_valido else None
        if run_valido and estudiante is None:
            mensajes.append(
                f"Fila {indice}: el estudiante {run_valido} no está matriculado en el curso de la evaluación."
            )
        if run_valido and run_valido in vistos:
            mensajes.append(f"Fila {indice}: RUN duplicado en el archivo ({run_valido}).")
        if run_valido:
            vistos.add(run_valido)

        puntaje: float | None = None
        porcentaje: float | None = None
        try:
            puntaje = _parse_float(fila.get("puntaje_o_nota"), "puntaje_o_nota")
            if puntaje is not None and not (0 <= puntaje <= 100):
                mensajes.append(f"Fila {indice}: puntaje_o_nota debe estar entre 0 y 100.")
        except ValueError as exc:
            mensajes.append(f"Fila {indice}: {exc}")
        try:
            porcentaje = _parse_float(fila.get("porcentaje_logro"), "porcentaje_logro")
            if porcentaje is not None and not (0 <= porcentaje <= 100):
                mensajes.append(f"Fila {indice}: porcentaje_logro debe estar entre 0 y 100.")
        except ValueError as exc:
            mensajes.append(f"Fila {indice}: {exc}")
        if puntaje is None and porcentaje is None:
            mensajes.append(f"Fila {indice}: debe indicar puntaje_o_nota o porcentaje_logro.")

        habilidades = _texto(fila.get("habilidades_detalle_json")) or None
        if habilidades is not None:
            try:
                json.loads(habilidades)
            except ValueError:
                mensajes.append(f"Fila {indice}: habilidades_detalle_json no es un JSON válido.")

        if mensajes:
            errores.extend(mensajes)
        elif estudiante is not None:
            validas.append((estudiante, puntaje, porcentaje, habilidades))

    if errores:
        return ResultadoImportacionDia(
            archivo=archivo_nombre,
            filas=len(filas),
            errores=len(errores),
            detalle_errores=errores,
        )

    existentes = {
        r.estudiante_id: r
        for r in db.query(DiaResultadoEstudiante).filter(DiaResultadoEstudiante.evaluacion_id == evaluacion.id).all()
    }
    nuevos = 0
    actualizados = 0
    try:
        for estudiante, puntaje, porcentaje, habilidades in validas:
            tramo = tramo_para_resultado(puntaje, porcentaje, tramos)
            registro = existentes.get(estudiante.id)
            if registro is None:
                db.add(
                    DiaResultadoEstudiante(
                        evaluacion_id=evaluacion.id,
                        estudiante_id=estudiante.id,
                        puntaje_o_nota=puntaje,
                        porcentaje_logro=porcentaje,
                        tramo_clasificacion=tramo,
                        habilidades_detalle_json=habilidades,
                    )
                )
                nuevos += 1
            else:
                registro.puntaje_o_nota = puntaje
                registro.porcentaje_logro = porcentaje
                registro.tramo_clasificacion = tramo
                registro.habilidades_detalle_json = habilidades
                actualizados += 1
        db.commit()
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        return ResultadoImportacionDia(
            archivo=archivo_nombre,
            filas=len(filas),
            errores=1,
            detalle_errores=[f"Error al guardar resultados DIA: {exc}"],
        )
    return ResultadoImportacionDia(
        archivo=archivo_nombre,
        filas=len(filas),
        nuevos=nuevos,
        actualizados=actualizados,
        errores=0,
    )
