import csv
import io
import json
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.rbac import Contexto, require_module_permission
from app.core.security import constant_time_compare, new_csrf_token
from app.models.core_auth import Usuario, UsuarioEstablecimientoRol
from app.models.nomina import Curso, Estudiante, Matricula
from app.models.pme import PmeAccion, PmeEstandarSeleccionado, TallerSalida
from app.models.talleres import InstrumentoEvaluacion, TallerResultado
from app.services.audit_service import registrar_evento_sesion

router = APIRouter(prefix="/talleres", tags=["talleres"])

talleres_read = require_module_permission("TALLERES_EVAL", 1)
talleres_write = require_module_permission("TALLERES_EVAL", 2)

TIPOS_TALLER = ["TALLER", "SALIDA_PEDAGOGICA"]
TIPO_TALLER_LABELS = {"TALLER": "Taller", "SALIDA_PEDAGOGICA": "Salida pedagógica"}
TIPOS_INSTRUMENTO = ["RUBRICA", "PAUTA", "LISTA_COTEJO"]
TIPO_INSTRUMENTO_LABELS = {
    "RUBRICA": "Rúbrica",
    "PAUTA": "Pauta",
    "LISTA_COTEJO": "Lista de cotejo",
}
ESTADOS_VALIDACION = ["BORRADOR", "VALIDADO", "OBSERVADO"]
ESTADO_VALIDACION_LABELS = {
    "BORRADOR": "Borrador",
    "VALIDADO": "Validado",
    "OBSERVADO": "Observado",
}
ASISTENCIA_OPCIONES = ["PRESENTE", "AUSENTE", "JUSTIFICADO"]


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


def _parse_entero(valor: object) -> int | None:
    texto = _texto(valor)
    if not texto:
        return None
    try:
        return int(texto)
    except ValueError as exc:
        raise ValueError("Número inválido.") from exc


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


def _taller_de_contexto(db: Session, taller_id: int, ctx: Contexto) -> TallerSalida | None:
    return (
        db.query(TallerSalida)
        .join(PmeAccion, TallerSalida.pme_accion_id == PmeAccion.id)
        .join(PmeEstandarSeleccionado, PmeAccion.estandar_seleccionado_id == PmeEstandarSeleccionado.id)
        .filter(
            TallerSalida.id == taller_id,
            PmeEstandarSeleccionado.establecimiento_id == ctx.establecimiento_id,
            PmeEstandarSeleccionado.anio_escolar_id == ctx.anio_escolar_id,
        )
        .first()
    )


def _instrumento_de_contexto(db: Session, instrumento_id: int, ctx: Contexto) -> InstrumentoEvaluacion | None:
    return (
        db.query(InstrumentoEvaluacion)
        .filter(
            InstrumentoEvaluacion.id == instrumento_id,
            InstrumentoEvaluacion.establecimiento_id == ctx.establecimiento_id,
            InstrumentoEvaluacion.anio_escolar_id == ctx.anio_escolar_id,
        )
        .first()
    )


def _acciones_contexto(db: Session, ctx: Contexto) -> list[PmeAccion]:
    return (
        db.query(PmeAccion)
        .join(PmeEstandarSeleccionado, PmeAccion.estandar_seleccionado_id == PmeEstandarSeleccionado.id)
        .options(selectinload(PmeAccion.estandar_seleccionado).selectinload(PmeEstandarSeleccionado.estandar))
        .filter(
            PmeEstandarSeleccionado.establecimiento_id == ctx.establecimiento_id,
            PmeEstandarSeleccionado.anio_escolar_id == ctx.anio_escolar_id,
        )
        .order_by(PmeAccion.nombre)
        .all()
    )


def _usuarios_establecimiento(db: Session, ctx: Contexto) -> list[Usuario]:
    return (
        db.query(Usuario)
        .filter(
            Usuario.activo.is_(True),
            Usuario.id.in_(
                db.query(UsuarioEstablecimientoRol.usuario_id).filter(
                    UsuarioEstablecimientoRol.establecimiento_id == ctx.establecimiento_id
                )
            ),
        )
        .order_by(Usuario.nombre)
        .all()
    )


def _cursos_contexto(db: Session, ctx: Contexto) -> list[Curso]:
    return (
        db.query(Curso)
        .filter(Curso.establecimiento_id == ctx.establecimiento_id, Curso.anio_escolar_id == ctx.anio_escolar_id)
        .order_by(Curso.codigo_curso)
        .all()
    )


def _estudiantes_contexto(db: Session, ctx: Contexto, curso_id: int | None = None) -> list[Estudiante]:
    consulta = (
        db.query(Estudiante)
        .join(Matricula, Matricula.estudiante_id == Estudiante.id)
        .join(Curso, Matricula.curso_id == Curso.id)
        .filter(Curso.establecimiento_id == ctx.establecimiento_id, Curso.anio_escolar_id == ctx.anio_escolar_id)
    )
    if curso_id is not None:
        consulta = consulta.filter(Matricula.curso_id == curso_id)
    return consulta.order_by(Estudiante.apellidos, Estudiante.nombres).all()


def _instrumentos_contexto(db: Session, ctx: Contexto) -> list[InstrumentoEvaluacion]:
    return (
        db.query(InstrumentoEvaluacion)
        .filter(
            InstrumentoEvaluacion.establecimiento_id == ctx.establecimiento_id,
            InstrumentoEvaluacion.anio_escolar_id == ctx.anio_escolar_id,
        )
        .order_by(InstrumentoEvaluacion.nombre)
        .all()
    )


def _render_listado(
    request: Request,
    db: Session,
    dep: dict,
    *,
    error: str | None = None,
    guardado: bool = False,
    status_code: int = 200,
):
    ctx = dep["contexto"]
    talleres = (
        db.query(TallerSalida)
        .join(PmeAccion, TallerSalida.pme_accion_id == PmeAccion.id)
        .join(PmeEstandarSeleccionado, PmeAccion.estandar_seleccionado_id == PmeEstandarSeleccionado.id)
        .options(
            selectinload(TallerSalida.accion)
            .selectinload(PmeAccion.estandar_seleccionado)
            .selectinload(PmeEstandarSeleccionado.estandar),
            selectinload(TallerSalida.curso),
            selectinload(TallerSalida.docente),
        )
        .filter(
            PmeEstandarSeleccionado.establecimiento_id == ctx.establecimiento_id,
            PmeEstandarSeleccionado.anio_escolar_id == ctx.anio_escolar_id,
        )
        .order_by(TallerSalida.fecha_inicio.desc(), TallerSalida.id.desc())
        .all()
    )
    conteo_resultados = dict(
        db.query(TallerResultado.taller_id, func.count(TallerResultado.id)).group_by(TallerResultado.taller_id).all()
    )
    return _t(request).TemplateResponse(
        request,
        "talleres/lista.html",
        {
            "request": request,
            "talleres": talleres,
            "conteo_resultados": conteo_resultados,
            "acciones": _acciones_contexto(db, ctx),
            "cursos": _cursos_contexto(db, ctx),
            "usuarios": _usuarios_establecimiento(db, ctx),
            "total_instrumentos": len(_instrumentos_contexto(db, ctx)),
            "tipos_taller": TIPOS_TALLER,
            "tipo_taller_labels": TIPO_TALLER_LABELS,
            "puede_editar": dep["nivel"] >= 2,
            "guardado": guardado or request.query_params.get("guardado") == "1",
            "error": error,
            "csrf_token": request.session.get("csrf_token", ""),
        },
        status_code=status_code,
    )


def _render_detalle(
    request: Request,
    db: Session,
    dep: dict,
    taller: TallerSalida,
    *,
    error: str | None = None,
    guardado: bool = False,
    status_code: int = 200,
):
    ctx = dep["contexto"]
    resultados = (
        db.query(TallerResultado)
        .options(
            selectinload(TallerResultado.instrumento),
            selectinload(TallerResultado.estudiante),
        )
        .filter(TallerResultado.taller_id == taller.id)
        .order_by(TallerResultado.id)
        .all()
    )
    return _t(request).TemplateResponse(
        request,
        "talleres/detalle.html",
        {
            "request": request,
            "taller": taller,
            "instrumentos": _instrumentos_contexto(db, ctx),
            "resultados": resultados,
            "estudiantes": _estudiantes_contexto(db, ctx, taller.curso_id),
            "tipos_instrumento": TIPOS_INSTRUMENTO,
            "tipo_instrumento_labels": TIPO_INSTRUMENTO_LABELS,
            "estados_validacion": ESTADOS_VALIDACION,
            "estado_validacion_labels": ESTADO_VALIDACION_LABELS,
            "asistencia_opciones": ASISTENCIA_OPCIONES,
            "tipo_taller_labels": TIPO_TALLER_LABELS,
            "puede_editar": dep["nivel"] >= 2,
            "guardado": guardado or request.query_params.get("guardado") == "1",
            "error": error,
            "csrf_token": request.session.get("csrf_token", ""),
        },
        status_code=status_code,
    )


@router.get("")
def listar_talleres(request: Request, dep=Depends(talleres_read), db: Session = Depends(get_db)):
    return _render_listado(request, db, dep)


@router.post("")
async def crear_taller(request: Request, dep=Depends(talleres_write), db: Session = Depends(get_db)):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    accion_raw = _texto(form.get("pme_accion_id"))
    try:
        accion_id = int(accion_raw)
    except ValueError:
        return _render_listado(request, db, dep, error="Debe seleccionar una acción PME válida.", status_code=400)
    accion = (
        db.query(PmeAccion)
        .join(PmeEstandarSeleccionado, PmeAccion.estandar_seleccionado_id == PmeEstandarSeleccionado.id)
        .filter(
            PmeAccion.id == accion_id,
            PmeEstandarSeleccionado.establecimiento_id == ctx.establecimiento_id,
            PmeEstandarSeleccionado.anio_escolar_id == ctx.anio_escolar_id,
        )
        .first()
    )
    if accion is None:
        return _render_listado(
            request, db, dep, error="La acción PME indicada no pertenece al contexto.", status_code=400
        )
    tipo = (_texto(form.get("tipo")) or "TALLER").upper()
    if tipo not in TIPOS_TALLER:
        return _render_listado(request, db, dep, error="Tipo de taller/salida inválido.", status_code=400)
    nombre = _texto(form.get("nombre"))
    if not nombre:
        return _render_listado(request, db, dep, error="El nombre del taller/salida es obligatorio.", status_code=400)
    descripcion = _texto(form.get("descripcion")) or None
    try:
        fecha_inicio = _parse_fecha(form.get("fecha_inicio"))
        fecha_termino = _parse_fecha(form.get("fecha_termino"))
        curso_id = _parse_entero(form.get("curso_id"))
        docente_id = _parse_entero(form.get("docente_id"))
    except ValueError as exc:
        return _render_listado(request, db, dep, error=str(exc), status_code=400)
    if fecha_inicio and fecha_termino and fecha_termino < fecha_inicio:
        return _render_listado(
            request, db, dep, error="La fecha de término no puede ser anterior a la fecha de inicio.", status_code=400
        )
    if curso_id is not None:
        curso = db.get(Curso, curso_id)
        if (
            curso is None
            or curso.establecimiento_id != ctx.establecimiento_id
            or curso.anio_escolar_id != ctx.anio_escolar_id
        ):
            return _render_listado(request, db, dep, error="Curso inválido.", status_code=400)
    if docente_id is not None:
        docente_ok = (
            db.query(UsuarioEstablecimientoRol)
            .filter(
                UsuarioEstablecimientoRol.usuario_id == docente_id,
                UsuarioEstablecimientoRol.establecimiento_id == ctx.establecimiento_id,
            )
            .first()
        )
        if docente_ok is None:
            return _render_listado(request, db, dep, error="Docente inválido.", status_code=400)

    taller = TallerSalida(
        pme_accion_id=accion.id,
        tipo=tipo,
        nombre=nombre,
        descripcion=descripcion,
        curso_id=curso_id,
        docente_id=docente_id,
        fecha_inicio=fecha_inicio,
        fecha_termino=fecha_termino,
    )
    db.add(taller)
    db.flush()
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="TALLERES_EVAL",
        descripcion=f"Creó {TIPO_TALLER_LABELS[tipo].lower()} '{nombre}' para acción PME #{accion.id}",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url=f"/talleres/{taller.id}?guardado=1", status_code=303)


@router.get("/{taller_id}")
def detalle_taller(request: Request, taller_id: int, dep=Depends(talleres_read), db: Session = Depends(get_db)):
    ctx = dep["contexto"]
    taller = _taller_de_contexto(db, taller_id, ctx)
    if taller is None:
        raise HTTPException(status_code=404, detail="Taller no encontrado")
    return _render_detalle(request, db, dep, taller)


@router.post("/{taller_id}/instrumentos")
async def crear_instrumento(
    request: Request, taller_id: int, dep=Depends(talleres_write), db: Session = Depends(get_db)
):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    taller = _taller_de_contexto(db, taller_id, ctx)
    if taller is None:
        raise HTTPException(status_code=404, detail="Taller no encontrado")
    nombre = _texto(form.get("nombre"))
    if not nombre:
        return _render_detalle(
            request, db, dep, taller, error="El nombre del instrumento es obligatorio.", status_code=400
        )
    tipo = (_texto(form.get("tipo")) or "RUBRICA").upper()
    if tipo not in TIPOS_INSTRUMENTO:
        return _render_detalle(request, db, dep, taller, error="Tipo de instrumento inválido.", status_code=400)
    instrumento = InstrumentoEvaluacion(
        establecimiento_id=ctx.establecimiento_id,
        anio_escolar_id=ctx.anio_escolar_id,
        nombre=nombre,
        tipo=tipo,
        habilidades=_texto(form.get("habilidades")) or None,
        estado_validacion="BORRADOR",
    )
    db.add(instrumento)
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="TALLERES_EVAL",
        descripcion=f"Creó instrumento de evaluación '{nombre}'",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url=f"/talleres/{taller.id}?guardado=1", status_code=303)


@router.post("/instrumentos/{instrumento_id}/validar")
async def validar_instrumento(
    request: Request, instrumento_id: int, dep=Depends(talleres_write), db: Session = Depends(get_db)
):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    instrumento = _instrumento_de_contexto(db, instrumento_id, ctx)
    if instrumento is None:
        raise HTTPException(status_code=404, detail="Instrumento no encontrado")
    taller_id_raw = _texto(form.get("taller_id"))
    try:
        taller_id = int(taller_id_raw)
    except ValueError:
        raise HTTPException(status_code=404, detail="Taller no encontrado") from None
    taller = _taller_de_contexto(db, taller_id, ctx)
    if taller is None:
        raise HTTPException(status_code=404, detail="Taller no encontrado")
    estado = (_texto(form.get("estado")) or "BORRADOR").upper()
    if estado not in ESTADOS_VALIDACION:
        return _render_detalle(request, db, dep, taller, error="Estado de validación inválido.", status_code=400)
    instrumento.estado_validacion = estado
    instrumento.retroalimentacion_utp = _texto(form.get("retroalimentacion_utp")) or None
    registrar_evento_sesion(
        db,
        request,
        accion="EDITÓ",
        modulo_codigo="TALLERES_EVAL",
        descripcion=f"Validó instrumento '{instrumento.nombre}' con estado {estado}",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url=f"/talleres/{taller.id}?guardado=1", status_code=303)


@router.post("/{taller_id}/resultados")
async def registrar_resultado(
    request: Request, taller_id: int, dep=Depends(talleres_write), db: Session = Depends(get_db)
):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    taller = _taller_de_contexto(db, taller_id, ctx)
    if taller is None:
        raise HTTPException(status_code=404, detail="Taller no encontrado")

    def _error(mensaje: str):
        return _render_detalle(request, db, dep, taller, error=mensaje, status_code=400)

    try:
        instrumento_id = int(_texto(form.get("instrumento_id")))
    except ValueError:
        return _error("Debe seleccionar un instrumento válido.")
    instrumento = _instrumento_de_contexto(db, instrumento_id, ctx)
    if instrumento is None:
        return _error("El instrumento no pertenece al contexto.")
    try:
        estudiante_id = int(_texto(form.get("estudiante_id")))
    except ValueError:
        return _error("Debe seleccionar un estudiante válido.")
    matricula = (
        db.query(Matricula)
        .join(Curso, Matricula.curso_id == Curso.id)
        .filter(
            Matricula.estudiante_id == estudiante_id,
            Curso.establecimiento_id == ctx.establecimiento_id,
            Curso.anio_escolar_id == ctx.anio_escolar_id,
        )
        .first()
    )
    if matricula is None:
        return _error("El estudiante no pertenece al establecimiento y año lectivo actuales.")
    if taller.curso_id is not None and matricula.curso_id != taller.curso_id:
        return _error("El estudiante no pertenece al curso del taller.")
    try:
        nota = _parse_float(form.get("nota"), "La nota")
    except ValueError as exc:
        return _error(str(exc))
    if nota is not None and not (1.0 <= nota <= 7.0):
        return _error("La nota debe estar entre 1.0 y 7.0.")
    asistencia = _texto(form.get("asistencia")).upper() or None
    if asistencia is not None and asistencia not in ASISTENCIA_OPCIONES:
        return _error("Valor de asistencia inválido.")
    habilidades = _texto(form.get("habilidades_json")) or None
    if habilidades is not None:
        try:
            json.loads(habilidades)
        except ValueError:
            return _error("habilidades_json no es un JSON válido.")

    resultado = (
        db.query(TallerResultado)
        .filter(
            TallerResultado.taller_id == taller.id,
            TallerResultado.instrumento_id == instrumento.id,
            TallerResultado.estudiante_id == estudiante_id,
        )
        .first()
    )
    es_nuevo = resultado is None
    if resultado is None:
        resultado = TallerResultado(taller_id=taller.id, instrumento_id=instrumento.id, estudiante_id=estudiante_id)
        db.add(resultado)
    resultado.nota = nota
    resultado.nivel_logro = _texto(form.get("nivel_logro")) or None
    resultado.asistencia = asistencia
    resultado.habilidades_json = habilidades
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ" if es_nuevo else "EDITÓ",
        modulo_codigo="TALLERES_EVAL",
        descripcion=f"{'Registró' if es_nuevo else 'Actualizó'} resultado de taller '{taller.nombre}'",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url=f"/talleres/{taller.id}?guardado=1", status_code=303)


@router.get("/{taller_id}/resultados/export")
def exportar_resultados(request: Request, taller_id: int, dep=Depends(talleres_read), db: Session = Depends(get_db)):
    ctx = dep["contexto"]
    taller = _taller_de_contexto(db, taller_id, ctx)
    if taller is None:
        raise HTTPException(status_code=404, detail="Taller no encontrado")
    resultados = (
        db.query(TallerResultado)
        .options(selectinload(TallerResultado.instrumento), selectinload(TallerResultado.estudiante))
        .filter(TallerResultado.taller_id == taller.id)
        .order_by(TallerResultado.id)
        .all()
    )
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(
        [
            "run_estudiante",
            "estudiante",
            "instrumento",
            "tipo_instrumento",
            "nota",
            "nivel_logro",
            "asistencia",
            "habilidades_json",
        ]
    )
    for resultado in resultados:
        escritor.writerow(
            [
                resultado.estudiante.run,
                f"{resultado.estudiante.apellidos}, {resultado.estudiante.nombres}",
                resultado.instrumento.nombre,
                TIPO_INSTRUMENTO_LABELS.get(resultado.instrumento.tipo, resultado.instrumento.tipo),
                resultado.nota if resultado.nota is not None else "",
                resultado.nivel_logro or "",
                resultado.asistencia or "",
                resultado.habilidades_json or "",
            ]
        )
    registrar_evento_sesion(
        db,
        request,
        accion="DESCARGÓ",
        modulo_codigo="TALLERES_EVAL",
        descripcion=f"Exportó resultados del taller '{taller.nombre}'",
    )
    db.commit()
    return Response(
        content="\ufeff" + salida.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="resultados_taller_{taller.id}.csv"'},
    )
