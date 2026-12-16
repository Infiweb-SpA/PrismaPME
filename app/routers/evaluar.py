from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.rbac import Contexto, require_module_permission
from app.core.security import constant_time_compare, new_csrf_token
from app.models.core_auth import AnioEscolar, Usuario, UsuarioEstablecimientoRol
from app.models.nomina import Curso
from app.models.pme import (
    CatalogoBuenaPractica,
    CatalogoEstandar,
    DiaHito,
    PlanLocal,
    PmeAccion,
    PmeEstandarSeleccionado,
    ReunionPlanLocal,
    TallerSalida,
)
from app.services.audit_service import registrar_evento_sesion

router = APIRouter(prefix="/evaluar", tags=["evaluar"])

evaluar_read = require_module_permission("EVALUAR_PME", 1)
evaluar_write = require_module_permission("EVALUAR_PME", 2)

ESTADOS_ACCION = ["EN_PREPARACION", "EN_CURSO", "COMPLETADA", "CANCELADA"]
ESTADO_LABELS = {
    "EN_PREPARACION": "En preparación",
    "EN_CURSO": "En curso",
    "COMPLETADA": "Completada",
    "CANCELADA": "Cancelada",
}
TIPOS_TALLER = ["TALLER", "SALIDA_PEDAGOGICA"]
TIPO_TALLER_LABELS = {"TALLER": "Taller", "SALIDA_PEDAGOGICA": "Salida pedagógica"}
HITOS_DIA = [
    (1, "Diagnóstico"),
    (2, "Monitoreo Intermedio"),
    (3, "Evaluación de Cierre"),
]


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


async def _formulario_con_csrf(request: Request):
    form = await request.form()
    if not constant_time_compare(request.session.get("csrf_token", ""), str(form.get("csrf_token", ""))):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    return form


def _catalogo_agrupado(db: Session) -> list[dict]:
    estandares = db.query(CatalogoEstandar).order_by(CatalogoEstandar.id).all()
    dimensiones: list[dict] = []
    for estandar in estandares:
        if not dimensiones or dimensiones[-1]["nombre"] != estandar.dimension:
            dimensiones.append({"nombre": estandar.dimension, "subdimensiones": []})
        dim = dimensiones[-1]
        if not dim["subdimensiones"] or dim["subdimensiones"][-1]["nombre"] != estandar.subdimension:
            dim["subdimensiones"].append({"nombre": estandar.subdimension, "estandares": []})
        dim["subdimensiones"][-1]["estandares"].append(estandar)
    return dimensiones


def _seleccion_de_contexto(db: Session, sel_id: int, ctx: Contexto) -> PmeEstandarSeleccionado | None:
    return (
        db.query(PmeEstandarSeleccionado)
        .filter(
            PmeEstandarSeleccionado.id == sel_id,
            PmeEstandarSeleccionado.establecimiento_id == ctx.establecimiento_id,
            PmeEstandarSeleccionado.anio_escolar_id == ctx.anio_escolar_id,
        )
        .first()
    )


def _accion_de_contexto(db: Session, accion_id: int, ctx: Contexto) -> PmeAccion | None:
    return (
        db.query(PmeAccion)
        .join(PmeEstandarSeleccionado, PmeAccion.estandar_seleccionado_id == PmeEstandarSeleccionado.id)
        .filter(
            PmeAccion.id == accion_id,
            PmeEstandarSeleccionado.establecimiento_id == ctx.establecimiento_id,
            PmeEstandarSeleccionado.anio_escolar_id == ctx.anio_escolar_id,
        )
        .first()
    )


def _asegurar_hitos_dia(db: Session, ctx: Contexto) -> list[DiaHito]:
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
    creado = False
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
            creado = True
    if creado:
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


def _render_seleccion(
    request: Request,
    db: Session,
    dep: dict,
    *,
    anio_ciclo_pme: int | None = None,
    error: str | None = None,
    status_code: int = 200,
):
    ctx = dep["contexto"]
    anio = db.get(AnioEscolar, ctx.anio_escolar_id)
    duracion = anio.duracion_ciclo_pme if anio and anio.duracion_ciclo_pme else 4
    seleccionados = (
        db.query(PmeEstandarSeleccionado)
        .filter(
            PmeEstandarSeleccionado.establecimiento_id == ctx.establecimiento_id,
            PmeEstandarSeleccionado.anio_escolar_id == ctx.anio_escolar_id,
        )
        .all()
    )
    seleccionados_ids = {s.estandar_id for s in seleccionados}
    ciclo_actual = seleccionados[0].anio_ciclo_pme if seleccionados else 1
    if anio_ciclo_pme is not None:
        ciclo_actual = min(max(anio_ciclo_pme, 1), max(duracion, 1))
    return _t(request).TemplateResponse(
        request,
        "evaluar/seleccion.html",
        {
            "request": request,
            "dimensiones": _catalogo_agrupado(db),
            "seleccionados_ids": seleccionados_ids,
            "ciclo_actual": ciclo_actual,
            "ciclos": list(range(1, max(duracion, 1) + 1)),
            "puede_editar": dep["nivel"] >= 2,
            "total_estandares": db.query(CatalogoEstandar).count(),
            "error": error,
            "guardado": request.query_params.get("guardado") == "1",
            "csrf_token": request.session.get("csrf_token", ""),
        },
        status_code=status_code,
    )


def _render_despliegue(
    request: Request,
    db: Session,
    dep: dict,
    *,
    error: str | None = None,
    guardado: bool = False,
    status_code: int = 200,
):
    ctx = dep["contexto"]
    seleccionados = (
        db.query(PmeEstandarSeleccionado)
        .options(
            selectinload(PmeEstandarSeleccionado.estandar),
            selectinload(PmeEstandarSeleccionado.hitos_dia),
            selectinload(PmeEstandarSeleccionado.acciones).selectinload(PmeAccion.responsable),
            selectinload(PmeEstandarSeleccionado.acciones).selectinload(PmeAccion.buenas_practicas),
            selectinload(PmeEstandarSeleccionado.acciones).selectinload(PmeAccion.talleres),
            selectinload(PmeEstandarSeleccionado.acciones)
            .selectinload(PmeAccion.planes_locales)
            .selectinload(PlanLocal.reuniones),
        )
        .join(CatalogoEstandar, PmeEstandarSeleccionado.estandar_id == CatalogoEstandar.id)
        .filter(
            PmeEstandarSeleccionado.establecimiento_id == ctx.establecimiento_id,
            PmeEstandarSeleccionado.anio_escolar_id == ctx.anio_escolar_id,
        )
        .order_by(CatalogoEstandar.id)
        .all()
    )
    buenas_practicas = db.query(CatalogoBuenaPractica).order_by(CatalogoBuenaPractica.codigo).all()
    usuarios = (
        db.query(Usuario)
        .filter(
            Usuario.activo.is_(True),
            Usuario.id.in_(
                select(UsuarioEstablecimientoRol.usuario_id).where(
                    UsuarioEstablecimientoRol.establecimiento_id == ctx.establecimiento_id
                )
            ),
        )
        .order_by(Usuario.nombre)
        .all()
    )
    cursos = (
        db.query(Curso)
        .filter(
            Curso.establecimiento_id == ctx.establecimiento_id,
            Curso.anio_escolar_id == ctx.anio_escolar_id,
        )
        .order_by(Curso.codigo_curso)
        .all()
    )
    hitos_dia = _asegurar_hitos_dia(db, ctx)
    return _t(request).TemplateResponse(
        request,
        "evaluar/despliegue.html",
        {
            "request": request,
            "seleccionados": seleccionados,
            "buenas_practicas": buenas_practicas,
            "usuarios": usuarios,
            "cursos": cursos,
            "hitos_dia": hitos_dia,
            "estados_accion": ESTADOS_ACCION,
            "estado_labels": ESTADO_LABELS,
            "tipos_taller": TIPOS_TALLER,
            "tipo_taller_labels": TIPO_TALLER_LABELS,
            "puede_editar": dep["nivel"] >= 2,
            "guardado": guardado or request.query_params.get("guardado") == "1",
            "error": error,
            "csrf_token": request.session.get("csrf_token", ""),
        },
        status_code=status_code,
    )


@router.get("")
def evaluar_inicio():
    return RedirectResponse(url="/evaluar/seleccion", status_code=303)


@router.get("/seleccion")
def seleccion_vista(
    request: Request,
    anio_ciclo_pme: str | None = None,
    dep=Depends(evaluar_read),
    db: Session = Depends(get_db),
):
    ciclo_val: int | None = None
    if anio_ciclo_pme and anio_ciclo_pme.strip():
        try:
            ciclo_val = int(anio_ciclo_pme)
        except ValueError:
            ciclo_val = None
    return _render_seleccion(request, db, dep, anio_ciclo_pme=ciclo_val)


@router.post("/seleccion")
async def guardar_seleccion(request: Request, dep=Depends(evaluar_write), db: Session = Depends(get_db)):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    anio = db.get(AnioEscolar, ctx.anio_escolar_id)
    duracion = anio.duracion_ciclo_pme if anio and anio.duracion_ciclo_pme else 4
    try:
        ciclo = int(_texto(form.get("anio_ciclo_pme")) or "1")
    except ValueError:
        ciclo = 1
    ciclo = min(max(ciclo, 1), max(duracion, 1))

    seleccionados_ids: set[int] = set()
    for raw in form.getlist("estandares"):
        try:
            seleccionados_ids.add(int(str(raw)))
        except ValueError:
            continue
    if seleccionados_ids:
        validos = {
            fila[0] for fila in db.query(CatalogoEstandar.id).filter(CatalogoEstandar.id.in_(seleccionados_ids)).all()
        }
        seleccionados_ids &= validos

    actuales = (
        db.query(PmeEstandarSeleccionado)
        .options(selectinload(PmeEstandarSeleccionado.acciones))
        .filter(
            PmeEstandarSeleccionado.establecimiento_id == ctx.establecimiento_id,
            PmeEstandarSeleccionado.anio_escolar_id == ctx.anio_escolar_id,
        )
        .all()
    )
    actuales_por_estandar = {s.estandar_id: s for s in actuales}
    bloqueados = [s for s in actuales if s.estandar_id not in seleccionados_ids and len(s.acciones) > 0]
    if bloqueados:
        codigos = ", ".join(s.estandar.codigo for s in bloqueados)
        return _render_seleccion(
            request,
            db,
            dep,
            anio_ciclo_pme=ciclo,
            error=f"No se puede desmarcar estándares con acciones PME asociadas: {codigos}.",
            status_code=400,
        )

    for seleccion in actuales:
        if seleccion.estandar_id not in seleccionados_ids:
            db.delete(seleccion)
    for estandar_id in seleccionados_ids:
        actual = actuales_por_estandar.get(estandar_id)
        if actual is None:
            db.add(
                PmeEstandarSeleccionado(
                    establecimiento_id=ctx.establecimiento_id,
                    anio_escolar_id=ctx.anio_escolar_id,
                    anio_ciclo_pme=ciclo,
                    estandar_id=estandar_id,
                )
            )
        else:
            actual.anio_ciclo_pme = ciclo
    registrar_evento_sesion(
        db,
        request,
        accion="EDITÓ",
        modulo_codigo="EVALUAR_PME",
        descripcion=f"Guardó selección de estándares PME ({len(seleccionados_ids)} estándares, ciclo {ciclo})",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url="/evaluar/despliegue?guardado=1", status_code=303)


@router.get("/despliegue")
def despliegue_vista(request: Request, dep=Depends(evaluar_read), db: Session = Depends(get_db)):
    return _render_despliegue(request, db, dep)


@router.post("/acciones")
async def guardar_accion(request: Request, dep=Depends(evaluar_write), db: Session = Depends(get_db)):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    sel_id_raw = _texto(form.get("estandar_seleccionado_id"))
    try:
        sel_id = int(sel_id_raw)
    except ValueError:
        return _render_despliegue(request, db, dep, error="Estándar seleccionado inválido.", status_code=400)
    seleccion_estandar = _seleccion_de_contexto(db, sel_id, ctx)
    if seleccion_estandar is None:
        raise HTTPException(status_code=404, detail="Estándar seleccionado no encontrado")

    accion_id_raw = _texto(form.get("accion_id"))
    accion: PmeAccion | None = None
    if accion_id_raw:
        try:
            accion_id = int(accion_id_raw)
        except ValueError:
            return _render_despliegue(request, db, dep, error="Acción inválida.", status_code=400)
        accion = _accion_de_contexto(db, accion_id, ctx)
        if accion is None:
            raise HTTPException(status_code=404, detail="Acción no encontrada")
        if accion.estandar_seleccionado_id != seleccion_estandar.id:
            return _render_despliegue(
                request, db, dep, error="La acción no pertenece al estándar indicado.", status_code=400
            )

    nombre = _texto(form.get("nombre"))
    if not nombre:
        return _render_despliegue(request, db, dep, error="El nombre de la acción es obligatorio.", status_code=400)
    descripcion = _texto(form.get("descripcion")) or None

    responsable_raw = _texto(form.get("responsable_id"))
    responsable_id: int | None = None
    if responsable_raw:
        try:
            responsable_id = int(responsable_raw)
        except ValueError:
            return _render_despliegue(request, db, dep, error="Responsable inválido.", status_code=400)
        asignado = (
            db.query(UsuarioEstablecimientoRol)
            .filter(
                UsuarioEstablecimientoRol.usuario_id == responsable_id,
                UsuarioEstablecimientoRol.establecimiento_id == ctx.establecimiento_id,
            )
            .first()
        )
        if asignado is None:
            return _render_despliegue(
                request, db, dep, error="El responsable no pertenece al establecimiento.", status_code=400
            )

    try:
        fecha_inicio = _parse_fecha(form.get("fecha_inicio"))
        fecha_termino = _parse_fecha(form.get("fecha_termino"))
        monto_estimado = _parse_entero(form.get("monto_estimado"))
    except ValueError as exc:
        return _render_despliegue(request, db, dep, error=str(exc), status_code=400)
    if fecha_inicio and fecha_termino and fecha_termino < fecha_inicio:
        return _render_despliegue(
            request,
            db,
            dep,
            error="La fecha de término no puede ser anterior a la fecha de inicio.",
            status_code=400,
        )
    if monto_estimado is not None and monto_estimado < 0:
        return _render_despliegue(request, db, dep, error="El monto estimado no puede ser negativo.", status_code=400)

    financiamiento_sep = _texto(form.get("financiamiento_sep")).lower() in ("1", "on", "si", "sí", "true")
    estado = (_texto(form.get("estado")) or "EN_PREPARACION").upper()
    if estado not in ESTADOS_ACCION:
        return _render_despliegue(request, db, dep, error="Estado de acción inválido.", status_code=400)

    bp_ids: set[int] = set()
    for raw in form.getlist("buenas_practicas"):
        try:
            bp_ids.add(int(str(raw)))
        except ValueError:
            continue
    buenas_practicas = (
        db.query(CatalogoBuenaPractica).filter(CatalogoBuenaPractica.id.in_(bp_ids)).all() if bp_ids else []
    )

    es_nueva = accion is None
    if accion is None:
        accion = PmeAccion(estandar_seleccionado_id=seleccion_estandar.id)
        db.add(accion)
    accion.nombre = nombre
    accion.descripcion = descripcion
    accion.responsable_id = responsable_id
    accion.fecha_inicio = fecha_inicio
    accion.fecha_termino = fecha_termino
    accion.financiamiento_sep = financiamiento_sep
    accion.monto_estimado = monto_estimado
    accion.estado = estado
    accion.buenas_practicas = buenas_practicas
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ" if es_nueva else "EDITÓ",
        modulo_codigo="EVALUAR_PME",
        descripcion=f"{'Creó' if es_nueva else 'Editó'} acción PME '{nombre}'",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(
        url=f"/evaluar/despliegue?guardado=1#estandar-{seleccion_estandar.id}",
        status_code=303,
    )


@router.post("/estandares/{sel_id}/meta")
async def guardar_meta_estandar(
    request: Request,
    sel_id: int,
    dep=Depends(evaluar_write),
    db: Session = Depends(get_db),
):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    seleccion = _seleccion_de_contexto(db, sel_id, ctx)
    if seleccion is None:
        raise HTTPException(status_code=404, detail="Estándar seleccionado no encontrado")
    seleccion.meta_anual = _texto(form.get("meta_anual")) or None
    seleccion.nivel_logro_inicial = _texto(form.get("nivel_logro_inicial")) or None
    seleccion.nivel_logro_final = _texto(form.get("nivel_logro_final")) or None
    registrar_evento_sesion(
        db,
        request,
        accion="EDITÓ",
        modulo_codigo="EVALUAR_PME",
        descripcion=f"Actualizó meta y niveles del estándar seleccionado #{seleccion.id}",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url=f"/evaluar/despliegue?guardado=1#estandar-{seleccion.id}", status_code=303)


@router.post("/estandares/{sel_id}/hitos")
async def guardar_hitos_dia(
    request: Request,
    sel_id: int,
    dep=Depends(evaluar_write),
    db: Session = Depends(get_db),
):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    _asegurar_hitos_dia(db, ctx)
    seleccion = _seleccion_de_contexto(db, sel_id, ctx)
    if seleccion is None:
        raise HTTPException(status_code=404, detail="Estándar seleccionado no encontrado")
    hito_ids: set[int] = set()
    for raw in form.getlist("hitos"):
        try:
            hito_ids.add(int(str(raw)))
        except ValueError:
            continue
    hitos = (
        db.query(DiaHito)
        .filter(
            DiaHito.id.in_(hito_ids),
            DiaHito.establecimiento_id == ctx.establecimiento_id,
            DiaHito.anio_escolar_id == ctx.anio_escolar_id,
        )
        .all()
        if hito_ids
        else []
    )
    seleccion.hitos_dia = hitos
    registrar_evento_sesion(
        db,
        request,
        accion="EDITÓ",
        modulo_codigo="EVALUAR_PME",
        descripcion=f"Vinculó hitos DIA al estándar seleccionado #{seleccion.id}",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url=f"/evaluar/despliegue?guardado=1#estandar-{seleccion.id}", status_code=303)


@router.post("/acciones/{accion_id}/talleres")
async def crear_taller_salida(
    request: Request,
    accion_id: int,
    dep=Depends(evaluar_write),
    db: Session = Depends(get_db),
):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    accion = _accion_de_contexto(db, accion_id, ctx)
    if accion is None:
        raise HTTPException(status_code=404, detail="Acción no encontrada")
    tipo = (_texto(form.get("tipo")) or "TALLER").upper()
    if tipo not in TIPOS_TALLER:
        return _render_despliegue(request, db, dep, error="Tipo de taller/salida inválido.", status_code=400)
    nombre = _texto(form.get("nombre"))
    if not nombre:
        return _render_despliegue(
            request, db, dep, error="El nombre del taller/salida es obligatorio.", status_code=400
        )
    try:
        fecha_inicio = _parse_fecha(form.get("fecha_inicio"))
        fecha_termino = _parse_fecha(form.get("fecha_termino"))
        curso_id = _parse_entero(form.get("curso_id"))
        docente_id = _parse_entero(form.get("docente_id"))
    except ValueError as exc:
        return _render_despliegue(request, db, dep, error=str(exc), status_code=400)
    if fecha_inicio and fecha_termino and fecha_termino < fecha_inicio:
        return _render_despliegue(
            request, db, dep, error="La fecha de término no puede ser anterior a la fecha de inicio.", status_code=400
        )
    if curso_id is not None:
        curso = db.get(Curso, curso_id)
        if (
            curso is None
            or curso.establecimiento_id != ctx.establecimiento_id
            or curso.anio_escolar_id != ctx.anio_escolar_id
        ):
            return _render_despliegue(request, db, dep, error="Curso inválido.", status_code=400)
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
            return _render_despliegue(request, db, dep, error="Docente inválido.", status_code=400)
    db.add(
        TallerSalida(
            pme_accion_id=accion.id,
            tipo=tipo,
            nombre=nombre,
            curso_id=curso_id,
            docente_id=docente_id,
            fecha_inicio=fecha_inicio,
            fecha_termino=fecha_termino,
        )
    )
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="EVALUAR_PME",
        descripcion=f"Creó {TIPO_TALLER_LABELS[tipo].lower()} '{nombre}' para acción PME #{accion.id}",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(
        url=f"/evaluar/despliegue?guardado=1#estandar-{accion.estandar_seleccionado_id}",
        status_code=303,
    )


@router.post("/acciones/{accion_id}/planes")
async def crear_plan_local(
    request: Request,
    accion_id: int,
    dep=Depends(evaluar_write),
    db: Session = Depends(get_db),
):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    accion = _accion_de_contexto(db, accion_id, ctx)
    if accion is None:
        raise HTTPException(status_code=404, detail="Acción no encontrada")
    nombre = _texto(form.get("nombre"))
    if not nombre:
        return _render_despliegue(request, db, dep, error="El nombre del plan local es obligatorio.", status_code=400)
    descripcion = _texto(form.get("descripcion")) or None
    db.add(
        PlanLocal(
            establecimiento_id=ctx.establecimiento_id,
            anio_escolar_id=ctx.anio_escolar_id,
            pme_accion_id=accion.id,
            nombre=nombre,
            descripcion=descripcion,
        )
    )
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="EVALUAR_PME",
        descripcion=f"Creó plan local '{nombre}' vinculado a acción PME #{accion.id}",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(
        url=f"/evaluar/despliegue?guardado=1#estandar-{accion.estandar_seleccionado_id}",
        status_code=303,
    )


@router.post("/planes/{plan_id}/reuniones")
async def crear_reunion_plan(
    request: Request,
    plan_id: int,
    dep=Depends(evaluar_write),
    db: Session = Depends(get_db),
):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    plan = (
        db.query(PlanLocal)
        .filter(
            PlanLocal.id == plan_id,
            PlanLocal.establecimiento_id == ctx.establecimiento_id,
            PlanLocal.anio_escolar_id == ctx.anio_escolar_id,
        )
        .first()
    )
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan local no encontrado")
    try:
        fecha = _parse_fecha(form.get("fecha"))
    except ValueError as exc:
        return _render_despliegue(request, db, dep, error=str(exc), status_code=400)
    if fecha is None:
        return _render_despliegue(request, db, dep, error="La fecha de la reunión es obligatoria.", status_code=400)
    db.add(
        ReunionPlanLocal(
            plan_local_id=plan.id,
            fecha=fecha,
            hora_inicio=_texto(form.get("hora_inicio")) or None,
            hora_termino=_texto(form.get("hora_termino")) or None,
            lugar=_texto(form.get("lugar")) or None,
            temario=_texto(form.get("temario")) or None,
        )
    )
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="EVALUAR_PME",
        descripcion=f"Agendó reunión para plan local '{plan.nombre}'",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    ancla = f"#estandar-{plan.accion.estandar_seleccionado_id}" if plan.accion is not None else ""
    return RedirectResponse(url=f"/evaluar/despliegue?guardado=1{ancla}", status_code=303)
