import csv
import io
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import cast

from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.models.core_auth import Usuario
from app.models.nomina import (
    Apoderado,
    Curso,
    Estudiante,
    EstudianteApoderado,
    LogImportacionAppoderado,
    Matricula,
)

COLUMNAS_REQUERIDAS = [
    "codigo_curso",
    "nivel",
    "letra",
    "run_estudiante",
    "nombres_estudiante",
    "apellidos_estudiante",
    "run_apoderado",
    "nombres_apoderado",
    "apellidos_apoderado",
]

COLUMNAS_PLANTILLA = [
    *COLUMNAS_REQUERIDAS,
    "fecha_nacimiento",
    "estado_matricula",
    "numero_lista",
    "es_prioritario_sep",
    "es_preferente_sep",
    "telefono_apoderado",
    "email_apoderado",
    "parentesco",
    "es_titular",
    "profesor_jefe_email",
]

ALIASES = {
    "curso": "codigo_curso",
    "codigo": "codigo_curso",
    "nombre_curso": "codigo_curso",
    "run": "run_estudiante",
    "rut": "run_estudiante",
    "rut_estudiante": "run_estudiante",
    "nombre_estudiante": "nombres_estudiante",
    "nombre": "nombres_estudiante",
    "nombres": "nombres_estudiante",
    "apellido_estudiante": "apellidos_estudiante",
    "apellidos": "apellidos_estudiante",
    "fecha_nac": "fecha_nacimiento",
    "fecha_de_nacimiento": "fecha_nacimiento",
    "estado": "estado_matricula",
    "prioritario_sep": "es_prioritario_sep",
    "sep_prioritario": "es_prioritario_sep",
    "preferente_sep": "es_preferente_sep",
    "sep_preferente": "es_preferente_sep",
    "rut_apoderado": "run_apoderado",
    "nombre_apoderado": "nombres_apoderado",
    "apellido_apoderado": "apellidos_apoderado",
    "telefono": "telefono_apoderado",
    "email": "email_apoderado",
    "correo": "email_apoderado",
    "correo_apoderado": "email_apoderado",
    "profesor_jefe": "profesor_jefe_email",
    "email_profesor_jefe": "profesor_jefe_email",
}


class ErrorArchivo(Exception):
    """Error estructural al leer el archivo de Appoderado."""


@dataclass
class ResultadoImportacion:
    archivo: str
    filas: int
    cursos_nuevos: int = 0
    cursos_actualizados: int = 0
    estudiantes_nuevos: int = 0
    estudiantes_actualizados: int = 0
    apoderados_nuevos: int = 0
    apoderados_actualizados: int = 0
    matriculas_nuevas: int = 0
    matriculas_actualizadas: int = 0
    relaciones_nuevas: int = 0
    relaciones_actualizadas: int = 0
    errores: int = 0
    detalle_errores: list[str] = field(default_factory=list)

    @property
    def total_nuevos(self) -> int:
        return (
            self.cursos_nuevos
            + self.estudiantes_nuevos
            + self.apoderados_nuevos
            + self.matriculas_nuevas
            + self.relaciones_nuevas
        )

    @property
    def total_actualizados(self) -> int:
        return (
            self.cursos_actualizados
            + self.estudiantes_actualizados
            + self.apoderados_actualizados
            + self.matriculas_actualizadas
            + self.relaciones_actualizadas
        )


def _normalizar_header(valor: object) -> str:
    texto = str(valor or "")
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    texto = texto.strip().lower()
    texto = re.sub(r"[^a-z0-9]+", "_", texto).strip("_")
    return ALIASES.get(texto, texto)


def _texto(valor: object) -> str:
    if valor is None:
        return ""
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y")
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor).strip()


def calcular_dv(cuerpo: str) -> str:
    suma = 0
    multiplicador = 2
    for caracter in reversed(cuerpo):
        suma += int(caracter) * multiplicador
        multiplicador += 1
        if multiplicador > 7:
            multiplicador = 2
    resto = 11 - (suma % 11)
    if resto == 11:
        return "0"
    if resto == 10:
        return "K"
    return str(resto)


def normalizar_run(valor: object) -> str:
    texto = _texto(valor).upper().replace(".", "").replace(" ", "")
    if not texto:
        raise ValueError("RUN vacío")
    if "-" in texto:
        partes = texto.split("-")
        if len(partes) != 2 or not partes[0].isdigit() or not partes[1]:
            raise ValueError(f"RUN con formato inválido: {valor}")
        cuerpo, dv = partes
    else:
        if len(texto) < 2 or not texto[:-1].isdigit():
            raise ValueError(f"RUN con formato inválido: {valor}")
        cuerpo, dv = texto[:-1], texto[-1]
    if not (1 <= len(cuerpo) <= 9):
        raise ValueError(f"RUN con formato inválido: {valor}")
    dv = dv.upper()
    if dv != calcular_dv(cuerpo):
        raise ValueError(f"RUN {valor} con dígito verificador inválido")
    return f"{cuerpo}-{dv}"


def _parse_bool(valor: object, default: bool = False) -> bool:
    texto = _texto(valor).lower()
    if not texto:
        return default
    if texto in ("1", "si", "sí", "true", "verdadero", "x", "yes"):
        return True
    if texto in ("0", "no", "false", "falso"):
        return False
    raise ValueError(f"Valor booleano inválido: {valor}")


def _parse_fecha(valor: object) -> date | None:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    texto = _texto(valor)
    if not texto:
        return None
    formatos = (
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%d/%m/%y",
        # Formatos que Excel puede generar al guardar el CSV en configuración en-US.
        "%m/%d/%Y",
        "%m-%d-%Y",
        "%m/%d/%y",
    )
    for formato in formatos:
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    raise ValueError(f"Fecha inválida: {texto}")


def _parse_int(valor: object) -> int | None:
    texto = _texto(valor)
    if not texto:
        return None
    try:
        if isinstance(valor, float):
            if not valor.is_integer():
                raise ValueError
            return int(valor)
        return int(texto)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Número entero inválido: {texto}") from exc


def _construir_filas(encabezados: list[str], filas_crudas: list[list[object]]) -> list[dict[str, object]]:
    encabezados_limpios = [_normalizar_header(c) for c in encabezados]
    con_nombre = [h for h in encabezados_limpios if h]
    if len(con_nombre) != len(set(con_nombre)):
        raise ErrorArchivo("El archivo contiene columnas duplicadas.")
    faltantes = [c for c in COLUMNAS_REQUERIDAS if c not in encabezados_limpios]
    if faltantes:
        raise ErrorArchivo("Faltan columnas obligatorias: " + ", ".join(faltantes))
    filas: list[dict[str, object]] = []
    for fila_cruda in filas_crudas:
        item: dict[str, object] = {}
        for indice, encabezado in enumerate(encabezados_limpios):
            if not encabezado:
                continue
            item[encabezado] = fila_cruda[indice] if indice < len(fila_cruda) else ""
        if any(_texto(valor) != "" for valor in item.values()):
            filas.append(item)
    if not filas:
        raise ErrorArchivo("El archivo no contiene filas de datos.")
    return filas


def _leer_csv(contenido: bytes) -> tuple[list[str], list[list[object]]]:
    texto = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            texto = contenido.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if texto is None:
        raise ErrorArchivo("No se pudo decodificar el archivo CSV.")
    muestra = "\n".join(texto.splitlines()[:5])
    delimitador = ","
    if muestra.count(";") > muestra.count(","):
        delimitador = ";"
    elif muestra.count("\t") > muestra.count(","):
        delimitador = "\t"
    lector = csv.reader(io.StringIO(texto), delimiter=delimitador)
    filas_crudas = [list(fila) for fila in lector if any(str(celda).strip() != "" for celda in fila)]
    if not filas_crudas:
        raise ErrorArchivo("El archivo está vacío.")
    return [str(c) for c in filas_crudas[0]], [list(f) for f in filas_crudas[1:]]


def _leer_xlsx(contenido: bytes) -> tuple[list[str], list[list[object]]]:
    try:
        libro = load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001
        raise ErrorArchivo("No se pudo leer el archivo XLSX.") from exc
    try:
        hoja = libro.active
        filas_crudas: list[list[object]] = []
        for fila in hoja.iter_rows(values_only=True):
            if any(celda is not None and str(celda).strip() != "" for celda in fila):
                filas_crudas.append(list(fila))
    finally:
        libro.close()
    if not filas_crudas:
        raise ErrorArchivo("El archivo está vacío.")
    return [str(c) if c is not None else "" for c in filas_crudas[0]], filas_crudas[1:]


def leer_archivo(contenido: bytes, nombre_archivo: str) -> list[dict[str, object]]:
    if not contenido:
        raise ErrorArchivo("El archivo está vacío.")
    nombre = (nombre_archivo or "").lower()
    if nombre.endswith(".csv"):
        encabezados, filas_crudas = _leer_csv(contenido)
    elif nombre.endswith(".xlsx"):
        encabezados, filas_crudas = _leer_xlsx(contenido)
    else:
        raise ErrorArchivo("Formato no soportado. Suba un archivo CSV o XLSX exportado desde Appoderado.")
    return _construir_filas(encabezados, filas_crudas)


def _validar_filas(filas: list[dict[str, object]]) -> tuple[list[dict[str, object]], list[str]]:
    validas: list[dict[str, object]] = []
    errores: list[str] = []
    vistos_estudiantes: set[str] = set()
    cursos_firma: dict[str, tuple[str, str]] = {}

    for indice, fila in enumerate(filas, start=2):
        mensajes: list[str] = []

        codigo_curso = _texto(fila.get("codigo_curso")).upper()
        if not codigo_curso:
            mensajes.append("codigo_curso es obligatorio")
        nivel = _texto(fila.get("nivel"))
        if not nivel:
            mensajes.append("nivel es obligatorio")
        letra = _texto(fila.get("letra")).upper()
        if not letra:
            mensajes.append("letra es obligatoria")

        nombres_est = _texto(fila.get("nombres_estudiante"))
        apellidos_est = _texto(fila.get("apellidos_estudiante"))
        if not nombres_est:
            mensajes.append("nombres_estudiante es obligatorio")
        if not apellidos_est:
            mensajes.append("apellidos_estudiante es obligatorio")

        run_est: str | None = None
        try:
            run_est = normalizar_run(fila.get("run_estudiante"))
        except ValueError as exc:
            mensajes.append(f"Estudiante: {exc}")

        if run_est is not None:
            if run_est in vistos_estudiantes:
                mensajes.append(f"RUN de estudiante duplicado en el archivo: {run_est}")
            else:
                vistos_estudiantes.add(run_est)

        if codigo_curso and nivel and letra:
            firma = cursos_firma.get(codigo_curso)
            if firma is not None and firma != (nivel, letra):
                mensajes.append(f"Curso {codigo_curso} con nivel/letra inconsistente en el archivo")
            else:
                cursos_firma[codigo_curso] = (nivel, letra)

        fecha_nacimiento: date | None = None
        try:
            fecha_nacimiento = _parse_fecha(fila.get("fecha_nacimiento"))
        except ValueError as exc:
            mensajes.append(str(exc))

        numero_lista: int | None = None
        try:
            numero_lista = _parse_int(fila.get("numero_lista"))
        except ValueError as exc:
            mensajes.append(str(exc))

        es_prioritario = False
        try:
            es_prioritario = _parse_bool(fila.get("es_prioritario_sep"), default=False)
        except ValueError as exc:
            mensajes.append(f"es_prioritario_sep: {exc}")

        es_preferente = False
        try:
            es_preferente = _parse_bool(fila.get("es_preferente_sep"), default=False)
        except ValueError as exc:
            mensajes.append(f"es_preferente_sep: {exc}")

        run_apod: str | None = None
        try:
            run_apod = normalizar_run(fila.get("run_apoderado"))
        except ValueError as exc:
            mensajes.append(f"Apoderado: {exc}")

        nombres_apod = _texto(fila.get("nombres_apoderado"))
        apellidos_apod = _texto(fila.get("apellidos_apoderado"))
        if not nombres_apod:
            mensajes.append("nombres_apoderado es obligatorio")
        if not apellidos_apod:
            mensajes.append("apellidos_apoderado es obligatorio")

        es_titular = True
        try:
            es_titular = _parse_bool(fila.get("es_titular"), default=True)
        except ValueError as exc:
            mensajes.append(f"es_titular: {exc}")

        if mensajes:
            errores.append(f"Fila {indice}: " + "; ".join(mensajes))
            continue

        validas.append(
            {
                "codigo_curso": codigo_curso,
                "nivel": nivel,
                "letra": letra,
                "run_estudiante": run_est,
                "nombres_estudiante": nombres_est,
                "apellidos_estudiante": apellidos_est,
                "fecha_nacimiento": fecha_nacimiento,
                "estado_matricula": _texto(fila.get("estado_matricula")).upper() or "REGULAR",
                "numero_lista": numero_lista,
                "es_prioritario_sep": es_prioritario,
                "es_preferente_sep": es_preferente,
                "run_apoderado": run_apod,
                "nombres_apoderado": nombres_apod,
                "apellidos_apoderado": apellidos_apod,
                "telefono_apoderado": _texto(fila.get("telefono_apoderado")) or None,
                "email_apoderado": _texto(fila.get("email_apoderado")) or None,
                "parentesco": _texto(fila.get("parentesco")) or "APODERADO",
                "es_titular": es_titular,
                "profesor_jefe_email": _texto(fila.get("profesor_jefe_email")).lower() or None,
            }
        )
    return validas, errores


def _resumen_errores(errores: list[str]) -> str:
    resumen = "\n".join(errores[:50])
    return resumen[:4000]


def importar_appoderado(
    db: Session,
    *,
    archivo_nombre: str,
    contenido: bytes,
    establecimiento_id: int,
    anio_escolar_id: int,
    usuario: Usuario | None = None,
) -> ResultadoImportacion:
    filas_count = 0
    validas: list[dict[str, object]] = []
    errores: list[str] = []
    try:
        filas = leer_archivo(contenido, archivo_nombre)
        filas_count = len(filas)
        validas, errores = _validar_filas(filas)
    except ErrorArchivo as exc:
        errores = [str(exc)]
    except Exception as exc:  # noqa: BLE001
        errores = [f"No se pudo procesar el archivo: {exc}"]

    if errores:
        log = LogImportacionAppoderado(
            fecha_hora=datetime.now(),
            usuario_id=usuario.id if usuario else None,
            usuario_nombre=usuario.nombre if usuario else "Sistema",
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
            archivo=archivo_nombre,
            filas=filas_count,
            registros_nuevos=0,
            registros_actualizados=0,
            errores=len(errores),
            detalle_errores=_resumen_errores(errores),
        )
        db.add(log)
        db.commit()
        return ResultadoImportacion(
            archivo=archivo_nombre,
            filas=filas_count,
            errores=len(errores),
            detalle_errores=errores,
        )

    cursos_nuevos = cursos_actualizados = 0
    estudiantes_nuevos = estudiantes_actualizados = 0
    apoderados_nuevos = apoderados_actualizados = 0
    matriculas_nuevas = matriculas_actualizadas = 0
    relaciones_nuevas = relaciones_actualizadas = 0

    usuarios_por_email = {u.email.lower(): u for u in db.query(Usuario).all()}
    try:
        for fila in validas:
            codigo_curso = str(fila["codigo_curso"])
            nivel = str(fila["nivel"])
            letra = str(fila["letra"])
            prof_email = fila["profesor_jefe_email"]
            profesor = usuarios_por_email.get(str(prof_email).lower()) if prof_email else None

            curso = (
                db.query(Curso)
                .filter(
                    Curso.establecimiento_id == establecimiento_id,
                    Curso.anio_escolar_id == anio_escolar_id,
                    Curso.codigo_curso == codigo_curso,
                )
                .first()
            )
            if curso is None:
                curso = Curso(
                    establecimiento_id=establecimiento_id,
                    anio_escolar_id=anio_escolar_id,
                    codigo_curso=codigo_curso,
                    nivel=nivel,
                    letra=letra,
                    profesor_jefe_id=profesor.id if profesor else None,
                )
                db.add(curso)
                cursos_nuevos += 1
            else:
                cambios = False
                if curso.nivel != nivel:
                    curso.nivel = nivel
                    cambios = True
                if curso.letra != letra:
                    curso.letra = letra
                    cambios = True
                if profesor is not None and curso.profesor_jefe_id != profesor.id:
                    curso.profesor_jefe_id = profesor.id
                    cambios = True
                if cambios:
                    cursos_actualizados += 1

            run_est = str(fila["run_estudiante"])
            estudiante = db.query(Estudiante).filter(Estudiante.run == run_est).first()
            if estudiante is None:
                estudiante = Estudiante(
                    run=run_est,
                    nombres=str(fila["nombres_estudiante"]),
                    apellidos=str(fila["apellidos_estudiante"]),
                    fecha_nacimiento=fila["fecha_nacimiento"],
                    estado_matricula=str(fila["estado_matricula"]),
                )
                db.add(estudiante)
                estudiantes_nuevos += 1
            else:
                cambios = False
                if estudiante.nombres != fila["nombres_estudiante"]:
                    estudiante.nombres = str(fila["nombres_estudiante"])
                    cambios = True
                if estudiante.apellidos != fila["apellidos_estudiante"]:
                    estudiante.apellidos = str(fila["apellidos_estudiante"])
                    cambios = True
                if estudiante.fecha_nacimiento != fila["fecha_nacimiento"]:
                    estudiante.fecha_nacimiento = cast(date | None, fila["fecha_nacimiento"])
                    cambios = True
                if estudiante.estado_matricula != fila["estado_matricula"]:
                    estudiante.estado_matricula = str(fila["estado_matricula"])
                    cambios = True
                if cambios:
                    estudiantes_actualizados += 1

            run_apod = str(fila["run_apoderado"])
            apoderado = db.query(Apoderado).filter(Apoderado.run == run_apod).first()
            if apoderado is None:
                apoderado = Apoderado(
                    run=run_apod,
                    nombres=str(fila["nombres_apoderado"]),
                    apellidos=str(fila["apellidos_apoderado"]),
                    telefono=fila["telefono_apoderado"],
                    email=fila["email_apoderado"],
                )
                db.add(apoderado)
                apoderados_nuevos += 1
            else:
                cambios = False
                if apoderado.nombres != fila["nombres_apoderado"]:
                    apoderado.nombres = str(fila["nombres_apoderado"])
                    cambios = True
                if apoderado.apellidos != fila["apellidos_apoderado"]:
                    apoderado.apellidos = str(fila["apellidos_apoderado"])
                    cambios = True
                if apoderado.telefono != fila["telefono_apoderado"]:
                    apoderado.telefono = cast(str | None, fila["telefono_apoderado"])
                    cambios = True
                if apoderado.email != fila["email_apoderado"]:
                    apoderado.email = cast(str | None, fila["email_apoderado"])
                    cambios = True
                if cambios:
                    apoderados_actualizados += 1

            db.flush()

            matricula = (
                db.query(Matricula)
                .filter(
                    Matricula.estudiante_id == estudiante.id,
                    Matricula.anio_escolar_id == anio_escolar_id,
                )
                .first()
            )
            if matricula is None:
                matricula = Matricula(
                    estudiante_id=estudiante.id,
                    curso_id=curso.id,
                    anio_escolar_id=anio_escolar_id,
                    numero_lista=fila["numero_lista"],
                    es_prioritario_sep=bool(fila["es_prioritario_sep"]),
                    es_preferente_sep=bool(fila["es_preferente_sep"]),
                )
                db.add(matricula)
                matriculas_nuevas += 1
            else:
                cambios = False
                if matricula.curso_id != curso.id:
                    matricula.curso_id = curso.id
                    cambios = True
                if matricula.numero_lista != fila["numero_lista"]:
                    matricula.numero_lista = cast(int | None, fila["numero_lista"])
                    cambios = True
                if matricula.es_prioritario_sep != bool(fila["es_prioritario_sep"]):
                    matricula.es_prioritario_sep = bool(fila["es_prioritario_sep"])
                    cambios = True
                if matricula.es_preferente_sep != bool(fila["es_preferente_sep"]):
                    matricula.es_preferente_sep = bool(fila["es_preferente_sep"])
                    cambios = True
                if cambios:
                    matriculas_actualizadas += 1

            es_titular = bool(fila["es_titular"])
            if es_titular:
                otras = (
                    db.query(EstudianteApoderado)
                    .filter(
                        EstudianteApoderado.estudiante_id == estudiante.id,
                        EstudianteApoderado.apoderado_id != apoderado.id,
                        EstudianteApoderado.es_titular.is_(True),
                    )
                    .all()
                )
                for otra in otras:
                    otra.es_titular = False
                    relaciones_actualizadas += 1

            relacion = (
                db.query(EstudianteApoderado)
                .filter(
                    EstudianteApoderado.estudiante_id == estudiante.id,
                    EstudianteApoderado.apoderado_id == apoderado.id,
                )
                .first()
            )
            if relacion is None:
                relacion = EstudianteApoderado(
                    estudiante_id=estudiante.id,
                    apoderado_id=apoderado.id,
                    parentesco=str(fila["parentesco"]),
                    es_titular=es_titular,
                )
                db.add(relacion)
                relaciones_nuevas += 1
            else:
                cambios = False
                if relacion.parentesco != fila["parentesco"]:
                    relacion.parentesco = str(fila["parentesco"])
                    cambios = True
                if relacion.es_titular != es_titular:
                    relacion.es_titular = es_titular
                    cambios = True
                if cambios:
                    relaciones_actualizadas += 1

            db.flush()
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        detalle = f"Error al guardar la nómina: {exc}"
        log = LogImportacionAppoderado(
            fecha_hora=datetime.now(),
            usuario_id=usuario.id if usuario else None,
            usuario_nombre=usuario.nombre if usuario else "Sistema",
            establecimiento_id=establecimiento_id,
            anio_escolar_id=anio_escolar_id,
            archivo=archivo_nombre,
            filas=filas_count,
            registros_nuevos=0,
            registros_actualizados=0,
            errores=1,
            detalle_errores=detalle[:4000],
        )
        db.add(log)
        db.commit()
        return ResultadoImportacion(
            archivo=archivo_nombre,
            filas=filas_count,
            errores=1,
            detalle_errores=[detalle],
        )

    resultado = ResultadoImportacion(
        archivo=archivo_nombre,
        filas=filas_count,
        cursos_nuevos=cursos_nuevos,
        cursos_actualizados=cursos_actualizados,
        estudiantes_nuevos=estudiantes_nuevos,
        estudiantes_actualizados=estudiantes_actualizados,
        apoderados_nuevos=apoderados_nuevos,
        apoderados_actualizados=apoderados_actualizados,
        matriculas_nuevas=matriculas_nuevas,
        matriculas_actualizadas=matriculas_actualizadas,
        relaciones_nuevas=relaciones_nuevas,
        relaciones_actualizadas=relaciones_actualizadas,
        errores=0,
        detalle_errores=[],
    )
    log = LogImportacionAppoderado(
        fecha_hora=datetime.now(),
        usuario_id=usuario.id if usuario else None,
        usuario_nombre=usuario.nombre if usuario else "Sistema",
        establecimiento_id=establecimiento_id,
        anio_escolar_id=anio_escolar_id,
        archivo=archivo_nombre,
        filas=filas_count,
        registros_nuevos=resultado.total_nuevos,
        registros_actualizados=resultado.total_actualizados,
        errores=0,
        detalle_errores=None,
    )
    db.add(log)
    db.commit()
    return resultado


def generar_plantilla_csv() -> str:
    def run(cuerpo: str) -> str:
        return f"{cuerpo}-{calcular_dv(cuerpo)}"

    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(COLUMNAS_PLANTILLA)
    escritor.writerow(
        [
            "4A",
            "4° Básico",
            "A",
            run("12345678"),
            "Ana María",
            "Pérez Soto",
            run("11111111"),
            "Juan",
            "Pérez Rojas",
            "15/03/2016",
            "REGULAR",
            "1",
            "SI",
            "NO",
            "+56911111111",
            "juan.perez@example.cl",
            "Padre",
            "SI",
            "utp@pme.cl",
        ]
    )
    escritor.writerow(
        [
            "4A",
            "4° Básico",
            "A",
            run("23456789"),
            "Luis",
            "Gómez Díaz",
            run("22222222"),
            "María",
            "Díaz Fuentes",
            "20/05/2016",
            "REGULAR",
            "2",
            "NO",
            "SI",
            "+56922222222",
            "maria.diaz@example.cl",
            "Madre",
            "SI",
            "utp@pme.cl",
        ]
    )
    escritor.writerow(
        [
            "4B",
            "4° Básico",
            "B",
            run("19876543"),
            "Sofía",
            "Muñoz Rojas",
            run("33333333"),
            "Pedro",
            "Muñoz Vega",
            "02/08/2016",
            "REGULAR",
            "1",
            "NO",
            "NO",
            "+56933333333",
            "pedro.munoz@example.cl",
            "Padre",
            "SI",
            "",
        ]
    )
    return salida.getvalue()
