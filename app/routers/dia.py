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
from app.services.audit_service import registrar_evento_sesion
from app.services.dia_import import (
    ResultadoImportacionDia,
    generar_plantilla_csv,
    importar_resultados_dia,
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
        .order_by(Curso.codigo_curso)
        .all()
    )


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
):
    ctx = dep["contexto"]
    hitos = _asegurar_hitos(db, ctx)
    _asegurar_escala(db, ctx)
    seleccionados = _seleccionados_contexto(db, ctx)
    hito_estandares_ids: dict[int, set[int]] = {h.id: set() for h in hitos}
    for seleccion in seleccionados:
        for hito in seleccion.hitos_dia:
            if hito.id in hito_estandares_ids:
                hito_estandares_ids[hito.id].add(seleccion.id)
    # Subdimensiones presentes entre los estándares seleccionados (para el Paso 2).
    subdimensiones: list[dict] = []
    por_subdimension: dict[str, dict] = {}
    for seleccion in seleccionados:
        clave = seleccion.estandar.subdimension
        if clave not in por_subdimension:
            por_subdimension[clave] = {
                "nombre": clave,
                "dimension": seleccion.estandar.dimension,
                "seleccion_ids": [],
                "codigos": [],
            }
            subdimensiones.append(por_subdimension[clave])
        por_subdimension[clave]["seleccion_ids"].append(seleccion.id)
        por_subdimension[clave]["codigos"].append(seleccion.estandar.codigo)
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
    return _t(request).TemplateResponse(
        request,
        "dia/index.html",
        {
            "request": request,
            "hitos": hitos,
            "seleccionados": seleccionados,
            "hito_estandares_ids": hito_estandares_ids,
            "subdimensiones": subdimensiones,
            "hito_subdimensiones_ids": hito_subdimensiones_ids,
            "evaluaciones": evaluaciones,
            "conteo_resultados": conteo_resultados,
            "cursos": _cursos_contexto(db, ctx),
            "areas": AREAS,
            "area_labels": AREA_LABELS,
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
        subdimensiones_raw = [_texto(v) for v in form.getlist("subdimensiones")]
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
        descripcion = f"Actualizó subdimensiones del hito DIA {hito.numero_hito} ({hito.nombre})"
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
    return RedirectResponse(url=f"/dia?guardado=1#hito-{hito.id}", status_code=303)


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
