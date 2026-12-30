import csv
import io
import json
from datetime import date, datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse, Response
from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.rbac import Contexto, require_module_permission
from app.core.security import constant_time_compare, new_csrf_token
from app.models.dia import (
    DiaEvaluacion,
    DiaResultadoEstudiante,
    EscalaTramoLogro,
)
from app.models.nomina import Curso, Estudiante, Matricula
from app.models.pme import (
    CatalogoEstandar,
    DiaHito,
    PmeEstandarSeleccionado,
)
from app.services.appoderado_import import normalizar_run
from app.services.audit_service import registrar_evento_sesion
from app.services.dia_import import (
    ResultadoImportacionDia,
    _normalizar_header,
    generar_plantilla_csv,
    importar_resultados_dia,
    leer_archivo_dia,
    tramo_para_resultado,
)

router = APIRouter(prefix="/dia", tags=["dia"])

dia_read = require_module_permission("DIA_HITOS", 1)
dia_write = require_module_permission("DIA_HITOS", 2)

TAMANO_MAXIMO_ARCHIVO = 5 * 1024 * 1024
HITOS_DIA = [
    (1, "Diagnóstico"),
    (2, "Monitoreo Intermedio"),
    (3, "Evaluación de Cierre"),
]
TRAMOS_INICIALES = [
    ("Insuficiente", 1.0, 3.9, 1),
    ("Parcialmente logrado", 4.0, 4.7, 2),
    ("Suficiente", 4.8, 5.4, 3),
    ("Logrado", 5.5, 7.0, 4),
    ("No realizado", 0.0, 0.0, 5),
]
NOMBRES_TRAMO = [nombre for nombre, _, _, _ in TRAMOS_INICIALES]
AREAS = ["ACADEMICA", "SOCIOEMOCIONAL"]
AREA_LABELS = {"ACADEMICA": "Académica", "SOCIOEMOCIONAL": "Socioemocional"}
# Asignaturas del plan de estudio por ciclo (columnas de la carga masiva del Paso 3).
ASIGNATURAS_POR_CICLO: dict[str, list[str]] = {
    "Primer ciclo básico (1°-4° básico)": [
        "Lenguaje y Comunicación",
        "Matemática",
        "Historia, Geografía y Ciencias Sociales",
        "Ciencias Naturales",
        "Inglés",
        "Artes Visuales",
        "Música",
        "Educación Física y Salud",
        "Tecnología",
        "Orientación",
        "Religión",
    ],
    "Segundo ciclo básico (5°-8° básico)": [
        "Lengua y Literatura",
        "Matemática",
        "Historia, Geografía y Ciencias Sociales",
        "Ciencias Naturales",
        "Inglés",
        "Artes Visuales",
        "Música",
        "Educación Física y Salud",
        "Tecnología",
        "Orientación",
        "Religión",
    ],
    "Primer ciclo enseñanza media (1°-2° medio)": [
        "Lengua y Literatura",
        "Matemática",
        "Historia, Geografía y Ciencias Sociales",
        "Ciencias Naturales",
        "Inglés",
        "Artes Visuales",
        "Música",
        "Educación Física y Salud",
        "Tecnología",
        "Orientación",
        "Religión",
    ],
    "Segundo ciclo enseñanza media (3°-4° medio)": [
        "Lengua y Literatura",
        "Matemática",
        "Educación Ciudadana",
        "Filosofía",
        "Inglés",
        "Ciencias para la Ciudadanía",
        "Historia, Geografía y Ciencias Sociales",
        "Artes Visuales",
        "Educación Física y Salud",
        "Orientación",
        "Religión",
    ],
}


def _t(request: Request):
    return request.app.state.templates


def _texto(valor: object) -> str:
    return "" if valor is None else str(valor).strip()


def _parse_fecha(valor: object) -> date | None:
    texto = _texto(valor)
    if not texto:
        return None
    try:
        return datetime.strptime(texto, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError("Fecha inválida (use formato AAAA-MM-DD).") from exc


def _parse_float(valor: object, campo: str) -> float | None:
    texto = _texto(valor).replace(",", ".")
    if not texto:
        return None
    try:
        return float(texto)
    except ValueError as exc:
        raise ValueError(f"{campo} debe ser numérico.") from exc


async def _formulario_con_csrf(request: Request):
    form = await request.form()
    if not constant_time_compare(request.session.get("csrf_token", ""), str(form.get("csrf_token", ""))):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    return form


def _asegurar_hitos(db: Session, ctx: Contexto) -> list[DiaHito]:
    hitos = (
        db.query(DiaHito)
        .filter(
            DiaHito.establecimiento_id == ctx.establecimiento_id,
            DiaHito.anio_escolar_id == ctx.anio_escolar_id,
        )
        .order_by(DiaHito.numero_hito)
        .all()
    )
    existentes = {h.numero_hito for h in hitos}
    if any(numero not in existentes for numero, _ in HITOS_DIA):
        for numero, nombre in HITOS_DIA:
            if numero not in existentes:
                db.add(
                    DiaHito(
                        establecimiento_id=ctx.establecimiento_id,
                        anio_escolar_id=ctx.anio_escolar_id,
                        numero_hito=numero,
                        nombre=nombre,
                    )
                )
        db.commit()
        hitos = (
            db.query(DiaHito)
            .filter(
                DiaHito.establecimiento_id == ctx.establecimiento_id,
                DiaHito.anio_escolar_id == ctx.anio_escolar_id,
            )
            .order_by(DiaHito.numero_hito)
            .all()
        )
    return hitos


def _asegurar_escala(db: Session, ctx: Contexto) -> list[EscalaTramoLogro]:
    tramos = (
        db.query(EscalaTramoLogro)
        .filter(
            EscalaTramoLogro.establecimiento_id == ctx.establecimiento_id,
            EscalaTramoLogro.anio_escolar_id == ctx.anio_escolar_id,
        )
        .order_by(EscalaTramoLogro.nota_min)
        .all()
    )
    if tramos:
        # Migra la escala legada (Logrado 4.0-4.7 / Cumplidor 5.5-7.0) a los nuevos nombres.
        por_nombre = {t.nombre: t for t in tramos}
        actualizado = False
        if "Cumplidor" in por_nombre or "Parcialmente logrado" not in por_nombre:
            legado = por_nombre.get("Logrado")
            # Solo renombra el tramo legado si aún tiene el rango 4.0-4.7.
            if legado is not None and legado.nota_min == 4.0 and legado.nota_max == 4.7:
                legado.nombre = "Parcialmente logrado"
                actualizado = True
            cumplidor = por_nombre.get("Cumplidor")
            if cumplidor is not None:
                cumplidor.nombre = "Logrado"
                actualizado = True
        nombres = {t.nombre for t in tramos}
        if "No realizado" not in nombres:
            db.add(
                EscalaTramoLogro(
                    establecimiento_id=ctx.establecimiento_id,
                    anio_escolar_id=ctx.anio_escolar_id,
                    nombre="No realizado",
                    nota_min=0.0,
                    nota_max=0.0,
                    orden=5,
                )
            )
            actualizado = True
        if actualizado:
            db.commit()
            tramos = (
                db.query(EscalaTramoLogro)
                .filter(
                    EscalaTramoLogro.establecimiento_id == ctx.establecimiento_id,
                    EscalaTramoLogro.anio_escolar_id == ctx.anio_escolar_id,
                )
                .order_by(EscalaTramoLogro.nota_min)
                .all()
            )
        return tramos
    if not tramos:
        for nombre, nota_min, nota_max, orden in TRAMOS_INICIALES:
            db.add(
                EscalaTramoLogro(
                    establecimiento_id=ctx.establecimiento_id,
                    anio_escolar_id=ctx.anio_escolar_id,
                    nombre=nombre,
                    nota_min=nota_min,
                    nota_max=nota_max,
                    orden=orden,
                )
            )
        db.commit()
        tramos = (
            db.query(EscalaTramoLogro)
            .filter(
                EscalaTramoLogro.establecimiento_id == ctx.establecimiento_id,
                EscalaTramoLogro.anio_escolar_id == ctx.anio_escolar_id,
            )
            .order_by(EscalaTramoLogro.nota_min)
            .all()
        )
    return tramos


def _hito_de_contexto(db: Session, hito_id: int, ctx: Contexto) -> DiaHito | None:
    return (
        db.query(DiaHito)
        .filter(
            DiaHito.id == hito_id,
            DiaHito.establecimiento_id == ctx.establecimiento_id,
            DiaHito.anio_escolar_id == ctx.anio_escolar_id,
        )
        .first()
    )


def _tramo_de_contexto(db: Session, tramo_id: int, ctx: Contexto) -> EscalaTramoLogro | None:
    return (
        db.query(EscalaTramoLogro)
        .filter(
            EscalaTramoLogro.id == tramo_id,
            EscalaTramoLogro.establecimiento_id == ctx.establecimiento_id,
            EscalaTramoLogro.anio_escolar_id == ctx.anio_escolar_id,
        )
        .first()
    )


def _evaluacion_de_contexto(db: Session, evaluacion_id: int, ctx: Contexto) -> DiaEvaluacion | None:
    return (
        db.query(DiaEvaluacion)
        .join(DiaHito, DiaEvaluacion.hito_id == DiaHito.id)
        .join(Curso, DiaEvaluacion.curso_id == Curso.id)
        .options(
            selectinload(DiaEvaluacion.hito),
            selectinload(DiaEvaluacion.curso),
            selectinload(DiaEvaluacion.estandar),
        )
        .filter(
            DiaEvaluacion.id == evaluacion_id,
            DiaHito.establecimiento_id == ctx.establecimiento_id,
            DiaHito.anio_escolar_id == ctx.anio_escolar_id,
            Curso.establecimiento_id == ctx.establecimiento_id,
            Curso.anio_escolar_id == ctx.anio_escolar_id,
        )
        .first()
    )


def _cursos_contexto(db: Session, ctx: Contexto) -> list[Curso]:
    return (
        db.query(Curso)
        .filter(Curso.establecimiento_id == ctx.establecimiento_id, Curso.anio_escolar_id == ctx.anio_escolar_id)
        .order_by(Curso.nivel, Curso.letra, Curso.codigo_curso)
        .all()
    )


def _ciclo_de_curso(curso: Curso) -> str:
    texto = (curso.nivel or "").lower()
    import re as _re

    numero = None
    m = _re.search(r"(\d+)", texto)
    if m:
        try:
            numero = int(m.group(1))
        except ValueError:
            numero = None
    es_medio = "medio" in texto
    es_basico = "b" in texto and "sico" in texto  # basico
    if es_medio:
        if numero is not None and numero <= 2:
            return "Primer ciclo enseñanza media (1°-2° medio)"
        if numero is not None and numero >= 3:
            return "Segundo ciclo enseñanza media (3°-4° medio)"
        return "Primer ciclo enseñanza media (1°-2° medio)"
    if es_basico or "básico" in texto or "basico" in texto:
        if numero is not None and numero <= 4:
            return "Primer ciclo básico (1°-4° básico)"
        if numero is not None and numero >= 5:
            return "Segundo ciclo básico (5°-8° básico)"
        return "Primer ciclo básico (1°-4° básico)"
    # Fallback por rango numerico cuando no hay palabra clave.
    if numero is not None:
        if numero <= 4:
            return "Primer ciclo básico (1°-4° básico)"
        if numero <= 8:
            return "Segundo ciclo básico (5°-8° básico)"
        if numero <= 10:
            return "Primer ciclo enseñanza media (1°-2° medio)"
        return "Segundo ciclo enseñanza media (3°-4° medio)"
    return "Otros"


def _agrupar_cursos_por_ciclo(cursos: list[Curso]) -> list[dict]:
    agrupado: dict[str, list[Curso]] = {}
    for curso in cursos:
        ciclo = _ciclo_de_curso(curso)
        agrupado.setdefault(ciclo, []).append(curso)
    # Orden estable de ciclos.
    orden = [
        "Primer ciclo básico (1°-4° básico)",
        "Segundo ciclo básico (5°-8° básico)",
        "Primer ciclo enseñanza media (1°-2° medio)",
        "Segundo ciclo enseñanza media (3°-4° medio)",
        "Otros",
    ]
    resultado = []
    for ciclo in orden:
        if ciclo in agrupado:
            resultado.append({"nivel": ciclo, "cursos": agrupado.pop(ciclo)})
    for ciclo, lista in agrupado.items():
        resultado.append({"nivel": ciclo, "cursos": lista})
    return resultado


def _seleccionados_contexto(db: Session, ctx: Contexto) -> list[PmeEstandarSeleccionado]:
    return (
        db.query(PmeEstandarSeleccionado)
        .options(selectinload(PmeEstandarSeleccionado.estandar), selectinload(PmeEstandarSeleccionado.hitos_dia))
        .join(CatalogoEstandar, PmeEstandarSeleccionado.estandar_id == CatalogoEstandar.id)
        .filter(
            PmeEstandarSeleccionado.establecimiento_id == ctx.establecimiento_id,
            PmeEstandarSeleccionado.anio_escolar_id == ctx.anio_escolar_id,
        )
        .order_by(CatalogoEstandar.codigo)
        .all()
    )


def _estudiantes_curso(db: Session, curso_id: int) -> list[Estudiante]:
    return (
        db.query(Estudiante)
        .join(Matricula, Matricula.estudiante_id == Estudiante.id)
        .filter(Matricula.curso_id == curso_id)
        .order_by(Estudiante.apellidos, Estudiante.nombres)
        .all()
    )


def _render_dia(
    request: Request,
    db: Session,
    dep: dict,
    *,
    error: str | None = None,
    guardado: bool = False,
    status_code: int = 200,
    paso3_hito_id: int | None = None,
    paso3_curso_id: int | None = None,
):
    ctx = dep["contexto"]
    hitos = _asegurar_hitos(db, ctx)
    _asegurar_escala(db, ctx)
    seleccionados = _seleccionados_contexto(db, ctx)
    hito_estandares_ids: dict[int, set[int]] = {h.id: set() for h in hitos}
    hito_estandares_catalogo_ids: dict[int, set[int]] = {h.id: set() for h in hitos}
    for seleccion in seleccionados:
        for hito in seleccion.hitos_dia:
            if hito.id in hito_estandares_ids:
                hito_estandares_ids[hito.id].add(seleccion.id)
                hito_estandares_catalogo_ids[hito.id].add(seleccion.estandar_id)
    # Todos los estándares del catálogo, desglosados por código (1.1, 1.2, ...), para el Paso 2.
    estandares_catalogo = db.query(CatalogoEstandar).all()
    estandares_catalogo.sort(key=lambda e: [int(p) if p.isdigit() else p for p in e.codigo.split(".")])
    # Subdimensiones presentes entre los estándares seleccionados (para el Paso 2).
    codigos_por_subdimension: dict[str, list[str]] = {}
    for estandar in db.query(CatalogoEstandar).all():
        codigos_por_subdimension.setdefault(estandar.subdimension, []).append(estandar.codigo)
    subdimensiones: list[dict] = []
    por_subdimension: dict[str, dict] = {}
    for seleccion in seleccionados:
        clave = seleccion.estandar.subdimension
        if clave not in por_subdimension:
            codigos = sorted(
                set(codigos_por_subdimension.get(clave, [])),
                key=lambda c: [int(p) if p.isdigit() else p for p in c.split(".")],
            )
            por_subdimension[clave] = {
                "nombre": clave,
                "dimension": seleccion.estandar.dimension,
                "seleccion_ids": [],
                "codigos": codigos,
            }
            subdimensiones.append(por_subdimension[clave])
        por_subdimension[clave]["seleccion_ids"].append(seleccion.id)
    hito_subdimensiones_ids: dict[int, set[str]] = {h.id: set() for h in hitos}
    for sub in subdimensiones:
        ids_sub = set(sub["seleccion_ids"])
        for hito in hitos:
            if hito_estandares_ids[hito.id] & ids_sub:
                hito_subdimensiones_ids[hito.id].add(sub["nombre"])
    evaluaciones = (
        db.query(DiaEvaluacion)
        .join(DiaHito, DiaEvaluacion.hito_id == DiaHito.id)
        .join(Curso, DiaEvaluacion.curso_id == Curso.id)
        .options(
            selectinload(DiaEvaluacion.hito),
            selectinload(DiaEvaluacion.curso),
            selectinload(DiaEvaluacion.estandar),
        )
        .filter(
            DiaHito.establecimiento_id == ctx.establecimiento_id,
            DiaHito.anio_escolar_id == ctx.anio_escolar_id,
            Curso.establecimiento_id == ctx.establecimiento_id,
            Curso.anio_escolar_id == ctx.anio_escolar_id,
        )
        .order_by(DiaEvaluacion.id.desc())
        .all()
    )
    conteo_resultados = dict(
        db.query(DiaResultadoEstudiante.evaluacion_id, func.count(DiaResultadoEstudiante.id))
        .group_by(DiaResultadoEstudiante.evaluacion_id)
        .all()
    )
    # Paso 3: tablas cargadas por CSV para el hito indicado (desde la query string o el override del POST).
    if paso3_hito_id is None:
        try:
            paso3_hito_id = int(request.query_params.get("hito_id", ""))
        except ValueError:
            paso3_hito_id = None
    paso3_hito = _hito_de_contexto(db, paso3_hito_id, ctx) if paso3_hito_id else None
    if paso3_curso_id is None:
        try:
            paso3_curso_id = int(request.query_params.get("curso_id", ""))
        except ValueError:
            paso3_curso_id = None
    paso3_curso = db.get(Curso, paso3_curso_id) if paso3_curso_id else None
    if paso3_curso is not None and (
        paso3_curso.establecimiento_id != ctx.establecimiento_id
        or paso3_curso.anio_escolar_id != ctx.anio_escolar_id
    ):
        paso3_curso = None
    paso3_ciclo = _ciclo_de_curso(paso3_curso) if paso3_curso is not None else None
    paso3_tablas: list[dict] = []
    if paso3_hito is not None:
        # Última evaluación por curso/asignatura dentro del hito y contexto.
        por_curso: dict[int, dict] = {}
        for evaluacion in (
            db.query(DiaEvaluacion)
            .join(Curso, DiaEvaluacion.curso_id == Curso.id)
            .options(selectinload(DiaEvaluacion.curso))
            .filter(
                DiaEvaluacion.hito_id == paso3_hito.id,
                Curso.establecimiento_id == ctx.establecimiento_id,
                Curso.anio_escolar_id == ctx.anio_escolar_id,
            )
            .order_by(DiaEvaluacion.id.desc())
            .all()
        ):
            if paso3_curso is not None and evaluacion.curso_id != paso3_curso.id:
                continue
            datos = por_curso.setdefault(evaluacion.curso_id, {"curso": evaluacion.curso, "evaluaciones": {}})
            datos["evaluaciones"].setdefault(evaluacion.asignatura_o_dimension, evaluacion)
        orden_cursos = {c.id: i for i, c in enumerate(_cursos_contexto(db, ctx))}
        for datos in sorted(por_curso.values(), key=lambda d: orden_cursos.get(d["curso"].id, 9999)):
            curso_tabla: Curso = datos["curso"]
            ciclo_tabla = _ciclo_de_curso(curso_tabla)
            canonicas = ASIGNATURAS_POR_CICLO.get(ciclo_tabla, [])
            asignaturas_tabla = [a for a in canonicas if a in datos["evaluaciones"]]
            asignaturas_tabla += sorted(a for a in datos["evaluaciones"] if a not in asignaturas_tabla)
            notas_por_asignatura: dict[str, dict[int, float]] = {}
            promedios_tabla: dict[str, str] = {}
            for asignatura in asignaturas_tabla:
                notas_asig: dict[int, float] = {}
                for resultado in datos["evaluaciones"][asignatura].resultados:
                    if resultado.puntaje_o_nota is not None:
                        notas_asig[resultado.estudiante_id] = resultado.puntaje_o_nota
                notas_por_asignatura[asignatura] = notas_asig
                if notas_asig:
                    promedio = sum(notas_asig.values()) / len(notas_asig)
                    promedios_tabla[asignatura] = f"{promedio:.1f}".replace(".", ",")
                else:
                    promedios_tabla[asignatura] = "—"
            filas_tabla = [
                {
                    "estudiante": estudiante,
                    "notas": {
                        asignatura: (
                            f"{notas_por_asignatura[asignatura][estudiante.id]:.1f}".replace(".", ",")
                            if estudiante.id in notas_por_asignatura[asignatura]
                            else "—"
                        )
                        for asignatura in asignaturas_tabla
                    },
                }
                for estudiante in _estudiantes_curso(db, curso_tabla.id)
            ]
            paso3_tablas.append(
                {
                    "curso": curso_tabla,
                    "ciclo": ciclo_tabla,
                    "asignaturas": asignaturas_tabla,
                    "filas": filas_tabla,
                    "promedios": promedios_tabla,
                }
            )
    return _t(request).TemplateResponse(
        request,
        "dia/index.html",
        {
            "request": request,
            "hitos": hitos,
            "seleccionados": seleccionados,
            "hito_estandares_ids": hito_estandares_ids,
            "hito_estandares_catalogo_ids": hito_estandares_catalogo_ids,
            "estandares_catalogo": estandares_catalogo,
            "subdimensiones": subdimensiones,
            "hito_subdimensiones_ids": hito_subdimensiones_ids,
            "evaluaciones": evaluaciones,
            "conteo_resultados": conteo_resultados,
            "cursos": _cursos_contexto(db, ctx),
            "cursos_por_ciclo": _agrupar_cursos_por_ciclo(_cursos_contexto(db, ctx)),
            "areas": AREAS,
            "area_labels": AREA_LABELS,
            "paso3_hito": paso3_hito,
            "paso3_curso": paso3_curso,
            "paso3_ciclo": paso3_ciclo,
            "paso3_tablas": paso3_tablas,
            "puede_editar": dep["nivel"] >= 2,
            "guardado": guardado or request.query_params.get("guardado") == "1",
            "error": error,
            "csrf_token": request.session.get("csrf_token", ""),
        },
        status_code=status_code,
    )


def _render_evaluacion(
    request: Request,
    db: Session,
    dep: dict,
    evaluacion: DiaEvaluacion,
    *,
    error: str | None = None,
    resultado_importacion: ResultadoImportacionDia | None = None,
    status_code: int = 200,
):
    resultados = (
        db.query(DiaResultadoEstudiante)
        .options(selectinload(DiaResultadoEstudiante.estudiante))
        .filter(DiaResultadoEstudiante.evaluacion_id == evaluacion.id)
        .order_by(DiaResultadoEstudiante.id)
        .all()
    )
    return _t(request).TemplateResponse(
        request,
        "dia/evaluacion.html",
        {
            "request": request,
            "evaluacion": evaluacion,
            "resultados": resultados,
            "estudiantes": _estudiantes_curso(db, evaluacion.curso_id),
            "resultado_importacion": resultado_importacion,
            "area_labels": AREA_LABELS,
            "puede_editar": dep["nivel"] >= 2,
            "guardado": request.query_params.get("guardado") == "1",
            "error": error,
            "csrf_token": request.session.get("csrf_token", ""),
        },
        status_code=status_code,
    )


def _render_escala(
    request: Request,
    db: Session,
    dep: dict,
    *,
    error: str | None = None,
    status_code: int = 200,
):
    ctx = dep["contexto"]
    tramos = _asegurar_escala(db, ctx)
    return _t(request).TemplateResponse(
        request,
        "dia/escala.html",
        {
            "request": request,
            "tramos": tramos,
            "nombres_tramo": NOMBRES_TRAMO,
            "puede_editar": dep["nivel"] >= 2,
            "guardado": request.query_params.get("guardado") == "1",
            "error": error,
            "csrf_token": request.session.get("csrf_token", ""),
        },
        status_code=status_code,
    )


@router.get("")
def vista_dia(request: Request, dep=Depends(dia_read), db: Session = Depends(get_db)):
    return _render_dia(request, db, dep)


@router.post("/hitos/fechas")
async def guardar_fechas_hitos(request: Request, dep=Depends(dia_write), db: Session = Depends(get_db)):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    hitos = _asegurar_hitos(db, ctx)
    datos: dict[int, tuple[date | None, date | None]] = {}
    for hito in hitos:
        try:
            fecha_inicio = _parse_fecha(form.get(f"fecha_inicio_{hito.id}"))
            fecha_cierre = _parse_fecha(form.get(f"fecha_cierre_{hito.id}"))
        except ValueError as exc:
            return _render_dia(request, db, dep, error=str(exc), status_code=400)
        if fecha_inicio and fecha_cierre and fecha_cierre < fecha_inicio:
            return _render_dia(
                request,
                db,
                dep,
                error="La fecha de cierre no puede ser anterior a la fecha de inicio.",
                status_code=400,
            )
        datos[hito.id] = (fecha_inicio, fecha_cierre)
    for hito in hitos:
        fecha_inicio, fecha_cierre = datos[hito.id]
        hito.fecha_inicio = fecha_inicio
        hito.fecha_cierre = fecha_cierre
    registrar_evento_sesion(
        db,
        request,
        accion="EDITÓ",
        modulo_codigo="DIA_HITOS",
        descripcion="Actualizó fechas de los hitos DIA",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url="/dia?guardado=1", status_code=303)


@router.post("/hitos/{hito_id}")
async def guardar_hito(request: Request, hito_id: int, dep=Depends(dia_write), db: Session = Depends(get_db)):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    _asegurar_hitos(db, ctx)
    hito = _hito_de_contexto(db, hito_id, ctx)
    if hito is None:
        raise HTTPException(status_code=404, detail="Hito DIA no encontrado")
    modo = (_texto(form.get("modo")) or "").lower()
    seleccionados = _seleccionados_contexto(db, ctx)
    if modo == "fechas":
        try:
            fecha_inicio = _parse_fecha(form.get("fecha_inicio"))
            fecha_cierre = _parse_fecha(form.get("fecha_cierre"))
        except ValueError as exc:
            return _render_dia(request, db, dep, error=str(exc), status_code=400)
        if fecha_inicio and fecha_cierre and fecha_cierre < fecha_inicio:
            return _render_dia(
                request,
                db,
                dep,
                error="La fecha de cierre no puede ser anterior a la fecha de inicio.",
                status_code=400,
            )
        hito.fecha_inicio = fecha_inicio
        hito.fecha_cierre = fecha_cierre
        descripcion = f"Actualizó fechas del hito DIA {hito.numero_hito} ({hito.nombre})"
    elif modo == "estandares":
        estandares_raw = form.getlist("estandares")
        subdimensiones_raw = [_texto(v) for v in form.getlist("subdimensiones")]
        if estandares_raw or not subdimensiones_raw:
            # Formulario actual: estándares individuales del catálogo (por código).
            ids_catalogo: set[int] = set()
            for raw in estandares_raw:
                try:
                    ids_catalogo.add(int(str(raw)))
                except ValueError:
                    return _render_dia(request, db, dep, error="Estándar seleccionado inválido.", status_code=400)
            ids_validos = {e.id for e in db.query(CatalogoEstandar.id).all()}
            if not ids_catalogo.issubset(ids_validos):
                return _render_dia(
                    request, db, dep, error="Uno de los estándares no pertenece al contexto.", status_code=400
                )
            por_estandar = {s.estandar_id: s for s in seleccionados}
            ciclo_default = seleccionados[0].anio_ciclo_pme if seleccionados else 1
            for estandar_id in ids_catalogo:
                if estandar_id not in por_estandar:
                    seleccion_nueva = PmeEstandarSeleccionado(
                        establecimiento_id=ctx.establecimiento_id,
                        anio_escolar_id=ctx.anio_escolar_id,
                        anio_ciclo_pme=ciclo_default,
                        estandar_id=estandar_id,
                    )
                    db.add(seleccion_nueva)
                    db.flush()
                    por_estandar[estandar_id] = seleccion_nueva
            for seleccion in por_estandar.values():
                if seleccion.estandar_id in ids_catalogo:
                    if hito not in seleccion.hitos_dia:
                        seleccion.hitos_dia.append(hito)
                elif hito in seleccion.hitos_dia:
                    seleccion.hitos_dia.remove(hito)
        else:
            # Compatibilidad: selección por subdimensión (todos sus estándares seleccionados).
            subs_validas = {s.estandar.subdimension for s in seleccionados}
            if any(sub not in subs_validas for sub in subdimensiones_raw if sub):
                return _render_dia(
                    request, db, dep, error="Una de las subdimensiones no pertenece al contexto.", status_code=400
                )
            subs_elegidas = {sub for sub in subdimensiones_raw if sub}
            ids_seleccionados = {s.id for s in seleccionados if s.estandar.subdimension in subs_elegidas}
            for seleccion in seleccionados:
                if seleccion.id in ids_seleccionados:
                    if hito not in seleccion.hitos_dia:
                        seleccion.hitos_dia.append(hito)
                elif hito in seleccion.hitos_dia:
                    seleccion.hitos_dia.remove(hito)
        descripcion = f"Actualizó estándares del hito DIA {hito.numero_hito} ({hito.nombre})"
    else:
        try:
            fecha_inicio = _parse_fecha(form.get("fecha_inicio"))
            fecha_cierre = _parse_fecha(form.get("fecha_cierre"))
        except ValueError as exc:
            return _render_dia(request, db, dep, error=str(exc), status_code=400)
        if fecha_inicio and fecha_cierre and fecha_cierre < fecha_inicio:
            return _render_dia(
                request,
                db,
                dep,
                error="La fecha de cierre no puede ser anterior a la fecha de inicio.",
                status_code=400,
            )
        ids_raw = form.getlist("estandares")
        ids_seleccionados = set()
        for raw in ids_raw:
            try:
                ids_seleccionados.add(int(str(raw)))
            except ValueError:
                return _render_dia(request, db, dep, error="Estándar seleccionado inválido.", status_code=400)
        ids_validos = {s.id for s in seleccionados}
        if not ids_seleccionados.issubset(ids_validos):
            return _render_dia(
                request, db, dep, error="Uno de los estándares no pertenece al contexto.", status_code=400
            )
        hito.fecha_inicio = fecha_inicio
        hito.fecha_cierre = fecha_cierre
        for seleccion in seleccionados:
            if seleccion.id in ids_seleccionados:
                if hito not in seleccion.hitos_dia:
                    seleccion.hitos_dia.append(hito)
            elif hito in seleccion.hitos_dia:
                seleccion.hitos_dia.remove(hito)
        descripcion = f"Actualizó hito DIA {hito.numero_hito} ({hito.nombre})"
    registrar_evento_sesion(
        db,
        request,
        accion="EDITÓ",
        modulo_codigo="DIA_HITOS",
        descripcion=descripcion,
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    ancla = f"hito-{hito.id}-paso2" if modo == "estandares" else f"hito-{hito.id}"
    return RedirectResponse(url=f"/dia?guardado=1#{ancla}", status_code=303)


@router.post("/evaluaciones/carga-masiva-csv")
async def cargar_notas_csv(
    request: Request,
    archivo: UploadFile = File(...),
    hito_id: str = Form(...),
    curso_id: str = Form(...),
    csrf_token: str = Form(...),
    dep=Depends(dia_write),
    db: Session = Depends(get_db),
):
    if not constant_time_compare(request.session.get("csrf_token", ""), csrf_token):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    ctx = dep["contexto"]
    _asegurar_hitos(db, ctx)
    try:
        hito = _hito_de_contexto(db, int(_texto(hito_id)), ctx)
    except ValueError:
        hito = None
    if hito is None:
        return _render_dia(request, db, dep, error="El hito DIA no pertenece al contexto.", status_code=400)
    try:
        curso_seleccionado = db.get(Curso, int(_texto(curso_id)))
    except ValueError:
        curso_seleccionado = None
    if curso_seleccionado is None or (
        curso_seleccionado.establecimiento_id != ctx.establecimiento_id
        or curso_seleccionado.anio_escolar_id != ctx.anio_escolar_id
    ):
        return _render_dia(
            request, db, dep, error="Curso inválido.", status_code=400, paso3_hito_id=hito.id
        )

    def _error(mensaje: str):
        return _render_dia(
            request,
            db,
            dep,
            error=mensaje,
            status_code=400,
            paso3_hito_id=hito.id,
            paso3_curso_id=curso_seleccionado.id,
        )

    nombre_archivo = (archivo.filename or "archivo")[:255]
    contenido = await archivo.read()
    if len(contenido) > TAMANO_MAXIMO_ARCHIVO:
        return _error("El archivo supera el tamaño máximo permitido (5 MB).")
    try:
        filas = leer_archivo_dia(contenido, nombre_archivo)
    except Exception as exc:  # noqa: BLE001 - ErrorArchivoDia y errores de lectura del archivo
        return _error(str(exc))
    if not filas:
        return _error("El archivo no contiene filas de estudiantes.")
    encabezados = set(filas[0].keys())
    clave_curso = "curso" if "curso" in encabezados else "codigo_curso" if "codigo_curso" in encabezados else None
    if clave_curso is None or "run_estudiante" not in encabezados:
        return _error("Falta la columna obligatoria curso o run_estudiante.")
    canonicas = {nombre for lista in ASIGNATURAS_POR_CICLO.values() for nombre in lista}
    columna_asignatura: dict[str, str] = {}
    for encabezado in encabezados:
        if encabezado in (clave_curso, "run_estudiante"):
            continue
        canonica = next((n for n in canonicas if _normalizar_header(n) == encabezado), None)
        if canonica is None:
            return _error(f"La columna '{encabezado}' no corresponde a una asignatura válida.")
        columna_asignatura[encabezado] = canonica
    if not columna_asignatura:
        return _error("El CSV debe incluir al menos una columna de asignatura con notas.")

    cursos_por_codigo = {
        curso.codigo_curso: curso
        for curso in db.query(Curso)
        .filter(Curso.establecimiento_id == ctx.establecimiento_id, Curso.anio_escolar_id == ctx.anio_escolar_id)
        .all()
    }
    estudiantes_por_curso: dict[int, dict[str, Estudiante]] = {}
    errores: list[str] = []
    validas: list[tuple] = []
    vistos: set[tuple[int, str, str]] = set()
    for indice, fila in enumerate(filas, start=2):
        mensajes: list[str] = []
        codigo_curso = _texto(fila.get(clave_curso))
        curso = cursos_por_codigo.get(codigo_curso)
        if curso is None:
            mensajes.append(f"Fila {indice}: el curso '{codigo_curso}' no existe en el contexto.")
        elif curso.id != curso_seleccionado.id:
            mensajes.append(
                f"Fila {indice}: el curso '{codigo_curso}' no coincide con el curso seleccionado "
                f"({curso_seleccionado.codigo_curso})."
            )
        run_valido: str | None = None
        try:
            run_valido = normalizar_run(fila.get("run_estudiante"))
        except ValueError as exc:
            mensajes.append(f"Fila {indice}: {exc}")
        estudiante: Estudiante | None = None
        if curso is not None and run_valido:
            if curso.id not in estudiantes_por_curso:
                estudiantes_por_curso[curso.id] = {est.run: est for est in _estudiantes_curso(db, curso.id)}
            estudiante = estudiantes_por_curso[curso.id].get(run_valido)
            if estudiante is None:
                mensajes.append(
                    f"Fila {indice}: el estudiante {run_valido} no está matriculado en el curso {codigo_curso}."
                )
        if curso is not None:
            asignaturas_ciclo = ASIGNATURAS_POR_CICLO.get(_ciclo_de_curso(curso), [])
            for encabezado, canonica in columna_asignatura.items():
                crudo = _texto(fila.get(encabezado))
                if not crudo:
                    continue
                if canonica not in asignaturas_ciclo:
                    mensajes.append(
                        f"Fila {indice}: la asignatura {canonica} no se imparte en el ciclo de {codigo_curso}."
                    )
                    continue
                clave_vista = (curso.id, run_valido or "", canonica)
                if run_valido and clave_vista in vistos:
                    mensajes.append(f"Fila {indice}: nota duplicada para {run_valido} en {canonica}.")
                    continue
                vistos.add(clave_vista)
                try:
                    nota = float(crudo.replace(",", "."))
                except ValueError:
                    mensajes.append(f"Fila {indice}: la nota de {canonica} debe ser numérica.")
                    continue
                if not (1.0 <= nota <= 7.0):
                    mensajes.append(f"Fila {indice}: la nota de {canonica} debe estar entre 1,0 y 7,0.")
                    continue
                if estudiante is not None:
                    validas.append((curso, estudiante, canonica, nota))
        if mensajes:
            errores.extend(mensajes)
    if errores:
        return _error(" ".join(errores[:10]))

    tramos = _asegurar_escala(db, ctx)
    guardadas = 0
    evaluaciones_por_clave: dict[tuple[int, str], DiaEvaluacion] = {}
    for curso, estudiante, asignatura, nota in validas:
        clave = (curso.id, asignatura)
        evaluacion = evaluaciones_por_clave.get(clave)
        if evaluacion is None:
            evaluacion = (
                db.query(DiaEvaluacion)
                .filter(
                    DiaEvaluacion.hito_id == hito.id,
                    DiaEvaluacion.curso_id == curso.id,
                    DiaEvaluacion.asignatura_o_dimension == asignatura,
                )
                .order_by(DiaEvaluacion.id.desc())
                .first()
            )
            if evaluacion is None:
                evaluacion = DiaEvaluacion(
                    hito_id=hito.id,
                    curso_id=curso.id,
                    area="ACADEMICA",
                    asignatura_o_dimension=asignatura,
                    estandar_id=None,
                )
                db.add(evaluacion)
                db.flush()
            evaluaciones_por_clave[clave] = evaluacion
        resultado = (
            db.query(DiaResultadoEstudiante)
            .filter(
                DiaResultadoEstudiante.evaluacion_id == evaluacion.id,
                DiaResultadoEstudiante.estudiante_id == estudiante.id,
            )
            .first()
        )
        if resultado is None:
            resultado = DiaResultadoEstudiante(evaluacion_id=evaluacion.id, estudiante_id=estudiante.id)
            db.add(resultado)
        resultado.puntaje_o_nota = nota
        resultado.porcentaje_logro = None
        resultado.tramo_clasificacion = tramo_para_resultado(nota, None, tramos)
        guardadas += 1
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="DIA_HITOS",
        descripcion=f"Cargó desde CSV {guardadas} notas DIA del hito {hito.numero_hito} ({nombre_archivo})",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(
        url=f"/dia?guardado=1&hito_id={hito.id}&curso_id={curso_seleccionado.id}#dia-paso3", status_code=303
    )


@router.post("/evaluaciones")
async def crear_evaluacion(request: Request, dep=Depends(dia_write), db: Session = Depends(get_db)):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    _asegurar_hitos(db, ctx)
    try:
        hito_id = int(_texto(form.get("hito_id")))
        curso_id = int(_texto(form.get("curso_id")))
    except ValueError:
        return _render_dia(request, db, dep, error="Debe seleccionar un hito y un curso válidos.", status_code=400)
    hito = _hito_de_contexto(db, hito_id, ctx)
    if hito is None:
        return _render_dia(request, db, dep, error="El hito DIA no pertenece al contexto.", status_code=400)
    curso = db.get(Curso, curso_id)
    if (
        curso is None
        or curso.establecimiento_id != ctx.establecimiento_id
        or curso.anio_escolar_id != ctx.anio_escolar_id
    ):
        return _render_dia(request, db, dep, error="Curso inválido.", status_code=400)
    area = (_texto(form.get("area")) or "ACADEMICA").upper()
    if area not in AREAS:
        return _render_dia(request, db, dep, error="Área DIA inválida.", status_code=400)
    asignatura = _texto(form.get("asignatura_o_dimension"))
    if not asignatura:
        return _render_dia(request, db, dep, error="La asignatura o dimensión es obligatoria.", status_code=400)
    estandar_raw = _texto(form.get("estandar_id"))
    estandar_id: int | None = None
    if estandar_raw:
        try:
            estandar_id = int(estandar_raw)
        except ValueError:
            return _render_dia(request, db, dep, error="Estándar PME inválido.", status_code=400)
        seleccion = (
            db.query(PmeEstandarSeleccionado)
            .filter(
                PmeEstandarSeleccionado.establecimiento_id == ctx.establecimiento_id,
                PmeEstandarSeleccionado.anio_escolar_id == ctx.anio_escolar_id,
                PmeEstandarSeleccionado.estandar_id == estandar_id,
            )
            .first()
        )
        if seleccion is None:
            return _render_dia(
                request, db, dep, error="El estándar PME no está seleccionado en el contexto.", status_code=400
            )
    evaluacion = DiaEvaluacion(
        hito_id=hito.id,
        curso_id=curso.id,
        area=area,
        asignatura_o_dimension=asignatura,
        estandar_id=estandar_id,
    )
    db.add(evaluacion)
    db.flush()
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="DIA_HITOS",
        descripcion=f"Creó evaluación DIA '{asignatura}' para {curso.codigo_curso} en hito {hito.numero_hito}",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url=f"/dia/evaluaciones/{evaluacion.id}?guardado=1", status_code=303)


@router.get("/evaluaciones/{evaluacion_id}")
def detalle_evaluacion(request: Request, evaluacion_id: int, dep=Depends(dia_read), db: Session = Depends(get_db)):
    ctx = dep["contexto"]
    evaluacion = _evaluacion_de_contexto(db, evaluacion_id, ctx)
    if evaluacion is None:
        raise HTTPException(status_code=404, detail="Evaluación DIA no encontrada")
    return _render_evaluacion(request, db, dep, evaluacion)


@router.post("/evaluaciones/{evaluacion_id}/resultados")
async def registrar_resultado_dia(
    request: Request, evaluacion_id: int, dep=Depends(dia_write), db: Session = Depends(get_db)
):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    evaluacion = _evaluacion_de_contexto(db, evaluacion_id, ctx)
    if evaluacion is None:
        raise HTTPException(status_code=404, detail="Evaluación DIA no encontrada")

    def _error(mensaje: str):
        return _render_evaluacion(request, db, dep, evaluacion, error=mensaje, status_code=400)

    try:
        estudiante_id = int(_texto(form.get("estudiante_id")))
    except ValueError:
        return _error("Debe seleccionar un estudiante válido.")
    matricula = (
        db.query(Matricula)
        .filter(Matricula.estudiante_id == estudiante_id, Matricula.curso_id == evaluacion.curso_id)
        .first()
    )
    if matricula is None:
        return _error("El estudiante no está matriculado en el curso de la evaluación.")
    try:
        puntaje = _parse_float(form.get("puntaje_o_nota"), "puntaje_o_nota")
        porcentaje = _parse_float(form.get("porcentaje_logro"), "porcentaje_logro")
    except ValueError as exc:
        return _error(str(exc))
    if puntaje is not None and not (0 <= puntaje <= 100):
        return _error("puntaje_o_nota debe estar entre 0 y 100.")
    if porcentaje is not None and not (0 <= porcentaje <= 100):
        return _error("porcentaje_logro debe estar entre 0 y 100.")
    if puntaje is None and porcentaje is None:
        return _error("Debe indicar puntaje_o_nota o porcentaje_logro.")
    habilidades = _texto(form.get("habilidades_detalle_json")) or None
    if habilidades is not None:
        try:
            json.loads(habilidades)
        except ValueError:
            return _error("habilidades_detalle_json no es un JSON válido.")
    tramos = _asegurar_escala(db, ctx)
    tramo = tramo_para_resultado(puntaje, porcentaje, tramos)
    resultado = (
        db.query(DiaResultadoEstudiante)
        .filter(
            DiaResultadoEstudiante.evaluacion_id == evaluacion.id,
            DiaResultadoEstudiante.estudiante_id == estudiante_id,
        )
        .first()
    )
    es_nuevo = resultado is None
    if resultado is None:
        resultado = DiaResultadoEstudiante(evaluacion_id=evaluacion.id, estudiante_id=estudiante_id)
        db.add(resultado)
    resultado.puntaje_o_nota = puntaje
    resultado.porcentaje_logro = porcentaje
    resultado.tramo_clasificacion = tramo
    resultado.habilidades_detalle_json = habilidades
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ" if es_nuevo else "EDITÓ",
        modulo_codigo="DIA_HITOS",
        descripcion=f"{'Registró' if es_nuevo else 'Actualizó'} resultado DIA de {evaluacion.asignatura_o_dimension}",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url=f"/dia/evaluaciones/{evaluacion.id}?guardado=1", status_code=303)


@router.get("/evaluaciones/{evaluacion_id}/plantilla")
def descargar_plantilla(request: Request, evaluacion_id: int, dep=Depends(dia_read), db: Session = Depends(get_db)):
    ctx = dep["contexto"]
    evaluacion = _evaluacion_de_contexto(db, evaluacion_id, ctx)
    if evaluacion is None:
        raise HTTPException(status_code=404, detail="Evaluación DIA no encontrada")
    contenido = "\ufeff" + generar_plantilla_csv()
    return Response(
        content=contenido,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="plantilla_resultados_dia.csv"'},
    )


@router.post("/evaluaciones/{evaluacion_id}/importar")
async def importar_resultados(
    request: Request,
    evaluacion_id: int,
    archivo: UploadFile = File(...),
    csrf_token: str = Form(...),
    dep=Depends(dia_write),
    db: Session = Depends(get_db),
):
    if not constant_time_compare(request.session.get("csrf_token", ""), csrf_token):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    ctx = dep["contexto"]
    evaluacion = _evaluacion_de_contexto(db, evaluacion_id, ctx)
    if evaluacion is None:
        raise HTTPException(status_code=404, detail="Evaluación DIA no encontrada")
    nombre_archivo = (archivo.filename or "archivo")[:255]
    contenido = await archivo.read()
    tramos = _asegurar_escala(db, ctx)
    if len(contenido) > TAMANO_MAXIMO_ARCHIVO:
        resultado = ResultadoImportacionDia(
            archivo=nombre_archivo,
            filas=0,
            errores=1,
            detalle_errores=["El archivo supera el tamaño máximo permitido (5 MB)."],
        )
    else:
        resultado = importar_resultados_dia(
            db,
            archivo_nombre=nombre_archivo,
            contenido=contenido,
            evaluacion=evaluacion,
            tramos=tramos,
        )
    registrar_evento_sesion(
        db,
        request,
        accion="IMPORTÓ",
        modulo_codigo="DIA_HITOS",
        descripcion=(
            f"Importó resultados DIA de '{evaluacion.asignatura_o_dimension}' "
            f"({resultado.filas} filas, {resultado.errores} errores)"
        ),
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return _render_evaluacion(request, db, dep, evaluacion, resultado_importacion=resultado)


@router.get("/evaluaciones/{evaluacion_id}/resultados/export")
def exportar_resultados_dia(request: Request, evaluacion_id: int, dep=Depends(dia_read), db: Session = Depends(get_db)):
    ctx = dep["contexto"]
    evaluacion = _evaluacion_de_contexto(db, evaluacion_id, ctx)
    if evaluacion is None:
        raise HTTPException(status_code=404, detail="Evaluación DIA no encontrada")
    resultados = (
        db.query(DiaResultadoEstudiante)
        .options(selectinload(DiaResultadoEstudiante.estudiante))
        .filter(DiaResultadoEstudiante.evaluacion_id == evaluacion.id)
        .order_by(DiaResultadoEstudiante.id)
        .all()
    )
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(
        [
            "run_estudiante",
            "estudiante",
            "puntaje_o_nota",
            "porcentaje_logro",
            "tramo_clasificacion",
            "habilidades_detalle_json",
        ]
    )
    for resultado in resultados:
        escritor.writerow(
            [
                resultado.estudiante.run,
                f"{resultado.estudiante.apellidos}, {resultado.estudiante.nombres}",
                resultado.puntaje_o_nota if resultado.puntaje_o_nota is not None else "",
                resultado.porcentaje_logro if resultado.porcentaje_logro is not None else "",
                resultado.tramo_clasificacion or "",
                resultado.habilidades_detalle_json or "",
            ]
        )
    registrar_evento_sesion(
        db,
        request,
        accion="DESCARGÓ",
        modulo_codigo="DIA_HITOS",
        descripcion=f"Exportó resultados DIA de '{evaluacion.asignatura_o_dimension}'",
    )
    db.commit()
    return Response(
        content="\ufeff" + salida.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="resultados_dia_{evaluacion.id}.csv"'},
    )


@router.get("/escala")
def vista_escala(request: Request, dep=Depends(dia_read), db: Session = Depends(get_db)):
    return _render_escala(request, db, dep)


def _validar_tramo(
    db: Session,
    ctx: Contexto,
    *,
    tramo_id: int | None,
    nombre: str,
    nota_min: float | None,
    nota_max: float | None,
) -> str | None:
    if not nombre:
        return "El nombre del tramo es obligatorio."
    # "No realizado" no corresponde a un rango de notas: se guarda como 0.0-0.0.
    if nombre == "No realizado":
        consulta_nr = db.query(EscalaTramoLogro).filter(
            EscalaTramoLogro.establecimiento_id == ctx.establecimiento_id,
            EscalaTramoLogro.anio_escolar_id == ctx.anio_escolar_id,
            EscalaTramoLogro.nombre == "No realizado",
        )
        if tramo_id is not None:
            consulta_nr = consulta_nr.filter(EscalaTramoLogro.id != tramo_id)
        if consulta_nr.first() is not None:
            return "Ya existe un tramo con el nombre 'No realizado'."
        return None
    if nota_min is None or nota_max is None:
        return "Debe indicar la nota mínima y máxima del tramo."
    if not (1.0 <= nota_min <= 7.0) or not (1.0 <= nota_max <= 7.0):
        return "Las notas del tramo deben estar entre 1.0 y 7.0."
    if nota_min > nota_max:
        return "La nota mínima no puede ser mayor que la nota máxima."
    consulta = db.query(EscalaTramoLogro).filter(
        EscalaTramoLogro.establecimiento_id == ctx.establecimiento_id,
        EscalaTramoLogro.anio_escolar_id == ctx.anio_escolar_id,
    )
    if tramo_id is not None:
        consulta = consulta.filter(EscalaTramoLogro.id != tramo_id)
    otros = consulta.all()
    if any(otro.nombre.lower() == nombre.lower() for otro in otros):
        return f"Ya existe un tramo con el nombre '{nombre}'."
    for otro in otros:
        if not (nota_max < otro.nota_min or nota_min > otro.nota_max):
            return f"El tramo se superpone con '{otro.nombre}' ({otro.nota_min}–{otro.nota_max})."
    return None


@router.post("/escala/nuevo")
async def crear_tramo(request: Request, dep=Depends(dia_write), db: Session = Depends(get_db)):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    _asegurar_escala(db, ctx)
    nombre = _texto(form.get("nombre"))
    try:
        nota_min = _parse_float(form.get("nota_min"), "nota_min")
        nota_max = _parse_float(form.get("nota_max"), "nota_max")
    except ValueError as exc:
        return _render_escala(request, db, dep, error=str(exc), status_code=400)
    error = _validar_tramo(db, ctx, tramo_id=None, nombre=nombre, nota_min=nota_min, nota_max=nota_max)
    if error:
        return _render_escala(request, db, dep, error=error, status_code=400)
    if nombre == "No realizado":
        nota_min, nota_max = 0.0, 0.0
    assert nota_min is not None and nota_max is not None
    max_orden = (
        db.query(func.max(EscalaTramoLogro.orden))
        .filter(
            EscalaTramoLogro.establecimiento_id == ctx.establecimiento_id,
            EscalaTramoLogro.anio_escolar_id == ctx.anio_escolar_id,
        )
        .scalar()
        or 0
    )
    db.add(
        EscalaTramoLogro(
            establecimiento_id=ctx.establecimiento_id,
            anio_escolar_id=ctx.anio_escolar_id,
            nombre=nombre,
            nota_min=nota_min,
            nota_max=nota_max,
            orden=max_orden + 1,
        )
    )
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="DIA_HITOS",
        descripcion=f"Creó tramo de logro '{nombre}' ({nota_min}–{nota_max})",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url="/dia/escala?guardado=1", status_code=303)


@router.post("/escala/{tramo_id}")
async def actualizar_tramo(request: Request, tramo_id: int, dep=Depends(dia_write), db: Session = Depends(get_db)):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    _asegurar_escala(db, ctx)
    tramo = _tramo_de_contexto(db, tramo_id, ctx)
    if tramo is None:
        raise HTTPException(status_code=404, detail="Tramo de logro no encontrado")
    nombre = _texto(form.get("nombre"))
    try:
        nota_min = _parse_float(form.get("nota_min"), "nota_min")
        nota_max = _parse_float(form.get("nota_max"), "nota_max")
    except ValueError as exc:
        return _render_escala(request, db, dep, error=str(exc), status_code=400)
    error = _validar_tramo(db, ctx, tramo_id=tramo.id, nombre=nombre, nota_min=nota_min, nota_max=nota_max)
    if error:
        return _render_escala(request, db, dep, error=error, status_code=400)
    if nombre == "No realizado":
        nota_min, nota_max = 0.0, 0.0
    assert nota_min is not None and nota_max is not None
    tramo.nombre = nombre
    tramo.nota_min = nota_min
    tramo.nota_max = nota_max
    registrar_evento_sesion(
        db,
        request,
        accion="EDITÓ",
        modulo_codigo="DIA_HITOS",
        descripcion=f"Actualizó tramo de logro '{nombre}' ({nota_min}–{nota_max})",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url="/dia/escala?guardado=1", status_code=303)
