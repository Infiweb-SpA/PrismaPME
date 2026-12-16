from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.core.rbac import Contexto, require_module_permission
from app.core.security import constant_time_compare, new_csrf_token
from app.models.core_auth import AnioEscolar, Establecimiento, Usuario, UsuarioEstablecimientoRol
from app.models.planes_locales import ReunionAsistente
from app.models.pme import PlanLocal, PmeAccion, PmeEstandarSeleccionado, ReunionPlanLocal
from app.services.audit_service import registrar_evento_sesion
from app.services.planes_locales_service import (
    parse_hora,
    validar_dia_reunion,
    validar_rango_horas,
)
from app.services.report_service import generar_acta_pdf, numero_acta

router = APIRouter(prefix="/planes-locales", tags=["planes_locales"])

planes_read = require_module_permission("PLANES_LOCALES", 1)
planes_write = require_module_permission("PLANES_LOCALES", 2)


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


async def _formulario_con_csrf(request: Request):
    form = await request.form()
    if not constant_time_compare(request.session.get("csrf_token", ""), str(form.get("csrf_token", ""))):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    return form


def _plan_de_contexto(db: Session, plan_id: int, ctx: Contexto) -> PlanLocal | None:
    return (
        db.query(PlanLocal)
        .filter(
            PlanLocal.id == plan_id,
            PlanLocal.establecimiento_id == ctx.establecimiento_id,
            PlanLocal.anio_escolar_id == ctx.anio_escolar_id,
        )
        .first()
    )


def _reunion_de_contexto(db: Session, reunion_id: int, ctx: Contexto) -> ReunionPlanLocal | None:
    return (
        db.query(ReunionPlanLocal)
        .join(PlanLocal, ReunionPlanLocal.plan_local_id == PlanLocal.id)
        .options(selectinload(ReunionPlanLocal.asistentes), selectinload(ReunionPlanLocal.plan))
        .filter(
            ReunionPlanLocal.id == reunion_id,
            PlanLocal.establecimiento_id == ctx.establecimiento_id,
            PlanLocal.anio_escolar_id == ctx.anio_escolar_id,
        )
        .first()
    )


def _asistente_de_contexto(db: Session, asistente_id: int, ctx: Contexto) -> ReunionAsistente | None:
    return (
        db.query(ReunionAsistente)
        .join(ReunionPlanLocal, ReunionAsistente.reunion_id == ReunionPlanLocal.id)
        .join(PlanLocal, ReunionPlanLocal.plan_local_id == PlanLocal.id)
        .options(selectinload(ReunionAsistente.reunion).selectinload(ReunionPlanLocal.asistentes))
        .filter(
            ReunionAsistente.id == asistente_id,
            PlanLocal.establecimiento_id == ctx.establecimiento_id,
            PlanLocal.anio_escolar_id == ctx.anio_escolar_id,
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
    planes = (
        db.query(PlanLocal)
        .options(
            selectinload(PlanLocal.accion).selectinload(PmeAccion.estandar_seleccionado),
            selectinload(PlanLocal.reuniones).selectinload(ReunionPlanLocal.asistentes),
        )
        .filter(
            PlanLocal.establecimiento_id == ctx.establecimiento_id,
            PlanLocal.anio_escolar_id == ctx.anio_escolar_id,
        )
        .order_by(PlanLocal.nombre)
        .all()
    )
    return _t(request).TemplateResponse(
        request,
        "planes_locales/lista.html",
        {
            "request": request,
            "planes": planes,
            "acciones": _acciones_contexto(db, ctx),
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
    plan: PlanLocal,
    *,
    error: str | None = None,
    guardado: bool = False,
    status_code: int = 200,
):
    ctx = dep["contexto"]
    reuniones = (
        db.query(ReunionPlanLocal)
        .options(selectinload(ReunionPlanLocal.asistentes))
        .filter(ReunionPlanLocal.plan_local_id == plan.id)
        .order_by(ReunionPlanLocal.fecha, ReunionPlanLocal.id)
        .all()
    )
    return _t(request).TemplateResponse(
        request,
        "planes_locales/detalle.html",
        {
            "request": request,
            "plan": plan,
            "reuniones": reuniones,
            "usuarios": _usuarios_establecimiento(db, ctx),
            "puede_editar": dep["nivel"] >= 2,
            "guardado": guardado or request.query_params.get("guardado") == "1",
            "error": error,
            "csrf_token": request.session.get("csrf_token", ""),
        },
        status_code=status_code,
    )


@router.get("")
def listar_planes(request: Request, dep=Depends(planes_read), db: Session = Depends(get_db)):
    return _render_listado(request, db, dep)


@router.post("")
async def crear_plan(request: Request, dep=Depends(planes_write), db: Session = Depends(get_db)):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    nombre = _texto(form.get("nombre"))
    if not nombre:
        return _render_listado(request, db, dep, error="El nombre del plan local es obligatorio.", status_code=400)
    descripcion = _texto(form.get("descripcion")) or None
    vinculo = _texto(form.get("vinculo_plan_estrategico")) or None
    accion_raw = _texto(form.get("pme_accion_id"))
    accion_id: int | None = None
    if accion_raw:
        try:
            accion_id = int(accion_raw)
        except ValueError:
            return _render_listado(request, db, dep, error="Acción PME inválida.", status_code=400)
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
            return _render_listado(request, db, dep, error="La acción PME no pertenece al contexto.", status_code=400)
    plan = PlanLocal(
        establecimiento_id=ctx.establecimiento_id,
        anio_escolar_id=ctx.anio_escolar_id,
        pme_accion_id=accion_id,
        nombre=nombre,
        descripcion=descripcion,
        vinculo_plan_estrategico=vinculo,
    )
    db.add(plan)
    db.flush()
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="PLANES_LOCALES",
        descripcion=f"Creó plan local '{nombre}'",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url=f"/planes-locales/{plan.id}?guardado=1", status_code=303)


@router.get("/{plan_id}")
def detalle_plan(request: Request, plan_id: int, dep=Depends(planes_read), db: Session = Depends(get_db)):
    ctx = dep["contexto"]
    plan = _plan_de_contexto(db, plan_id, ctx)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan local no encontrado")
    return _render_detalle(request, db, dep, plan)


@router.post("/{plan_id}/reuniones")
async def crear_reunion(request: Request, plan_id: int, dep=Depends(planes_write), db: Session = Depends(get_db)):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    plan = _plan_de_contexto(db, plan_id, ctx)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan local no encontrado")

    def _error(mensaje: str):
        return _render_detalle(request, db, dep, plan, error=mensaje, status_code=400)

    try:
        fecha = _parse_fecha(form.get("fecha"))
    except ValueError as exc:
        return _error(str(exc))
    if fecha is None:
        return _error("La fecha de la reunión es obligatoria.")
    try:
        validar_dia_reunion(fecha)
    except ValueError as exc:
        return _error(str(exc))
    try:
        hora_inicio = parse_hora(form.get("hora_inicio"))
        hora_termino = parse_hora(form.get("hora_termino"))
        validar_rango_horas(hora_inicio, hora_termino)
    except ValueError as exc:
        return _error(str(exc))
    reunion = ReunionPlanLocal(
        plan_local_id=plan.id,
        fecha=fecha,
        hora_inicio=hora_inicio,
        hora_termino=hora_termino,
        lugar=_texto(form.get("lugar")) or None,
        temario=_texto(form.get("temario")) or None,
        acuerdos=_texto(form.get("acuerdos")) or None,
    )
    db.add(reunion)
    db.flush()
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="PLANES_LOCALES",
        descripcion=f"Agendó reunión para plan local '{plan.nombre}'",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url=f"/planes-locales/{plan.id}?guardado=1#reunion-{reunion.id}", status_code=303)


@router.post("/reuniones/{reunion_id}/asistentes")
async def agregar_asistente(
    request: Request, reunion_id: int, dep=Depends(planes_write), db: Session = Depends(get_db)
):
    form = await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    reunion = _reunion_de_contexto(db, reunion_id, ctx)
    if reunion is None:
        raise HTTPException(status_code=404, detail="Reunión no encontrada")
    plan = _plan_de_contexto(db, reunion.plan_local_id, ctx)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan local no encontrado")

    def _error(mensaje: str):
        return _render_detalle(request, db, dep, plan, error=mensaje, status_code=400)

    usuario_raw = _texto(form.get("usuario_id"))
    usuario_id: int | None = None
    nombre_externo = _texto(form.get("nombre_externo")) or None
    if usuario_raw:
        try:
            usuario_id = int(usuario_raw)
        except ValueError:
            return _error("Usuario inválido.")
        asignacion = (
            db.query(UsuarioEstablecimientoRol)
            .filter(
                UsuarioEstablecimientoRol.usuario_id == usuario_id,
                UsuarioEstablecimientoRol.establecimiento_id == ctx.establecimiento_id,
            )
            .first()
        )
        if asignacion is None:
            return _error("El usuario no pertenece al establecimiento.")
        duplicado = (
            db.query(ReunionAsistente)
            .filter(ReunionAsistente.reunion_id == reunion.id, ReunionAsistente.usuario_id == usuario_id)
            .first()
        )
        if duplicado is not None:
            return _error("El usuario ya está registrado como asistente de esta reunión.")
    elif not nombre_externo:
        return _error("Debe seleccionar un usuario o indicar el nombre de un asistente externo.")
    firmo = _texto(form.get("firmo_asistencia")).lower() in ("1", "on", "si", "sí", "true")
    asistente = ReunionAsistente(
        reunion_id=reunion.id,
        usuario_id=usuario_id,
        nombre_externo=nombre_externo if usuario_id is None else None,
        cargo=_texto(form.get("cargo")) or None,
        firmo_asistencia=firmo,
        fecha_firma=datetime.now() if firmo else None,
    )
    db.add(asistente)
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="PLANES_LOCALES",
        descripcion=f"Agregó asistente a reunión del plan local '{plan.nombre}'",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url=f"/planes-locales/{plan.id}?guardado=1#reunion-{reunion.id}", status_code=303)


@router.post("/asistentes/{asistente_id}/firmar")
async def firmar_asistencia(
    request: Request, asistente_id: int, dep=Depends(planes_write), db: Session = Depends(get_db)
):
    await _formulario_con_csrf(request)
    ctx = dep["contexto"]
    asistente = _asistente_de_contexto(db, asistente_id, ctx)
    if asistente is None:
        raise HTTPException(status_code=404, detail="Asistente no encontrado")
    if not asistente.firmo_asistencia:
        asistente.firmo_asistencia = True
        asistente.fecha_firma = datetime.now()
        registrar_evento_sesion(
            db,
            request,
            accion="EDITÓ",
            modulo_codigo="PLANES_LOCALES",
            descripcion=f"Registró firma de asistencia de {asistente.nombre}",
        )
        db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(
        url=(f"/planes-locales/{asistente.reunion.plan_local_id}?guardado=1#reunion-{asistente.reunion_id}"),
        status_code=303,
    )


@router.get("/reuniones/{reunion_id}/acta")
def ver_acta(request: Request, reunion_id: int, dep=Depends(planes_read), db: Session = Depends(get_db)):
    ctx = dep["contexto"]
    reunion = _reunion_de_contexto(db, reunion_id, ctx)
    if reunion is None:
        raise HTTPException(status_code=404, detail="Reunión no encontrada")
    plan = _plan_de_contexto(db, reunion.plan_local_id, ctx)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan local no encontrado")
    anio = db.get(AnioEscolar, ctx.anio_escolar_id)
    establecimiento = db.get(Establecimiento, ctx.establecimiento_id)
    numero = numero_acta(reunion.id, anio.anio if anio else None)
    return _t(request).TemplateResponse(
        request,
        "planes_locales/acta.html",
        {
            "request": request,
            "plan": plan,
            "reunion": reunion,
            "asistentes": reunion.asistentes,
            "numero": numero,
            "establecimiento": establecimiento,
            "anio": anio,
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


@router.get("/reuniones/{reunion_id}/acta.pdf")
def descargar_acta(request: Request, reunion_id: int, dep=Depends(planes_read), db: Session = Depends(get_db)):
    ctx = dep["contexto"]
    reunion = _reunion_de_contexto(db, reunion_id, ctx)
    if reunion is None:
        raise HTTPException(status_code=404, detail="Reunión no encontrada")
    plan = _plan_de_contexto(db, reunion.plan_local_id, ctx)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan local no encontrado")
    anio = db.get(AnioEscolar, ctx.anio_escolar_id)
    establecimiento = db.get(Establecimiento, ctx.establecimiento_id)
    numero = numero_acta(reunion.id, anio.anio if anio else None)
    asistentes = [
        {
            "nombre": asistente.nombre,
            "cargo": asistente.cargo or "",
            "firmo": asistente.firmo_asistencia,
            "fecha_firma": asistente.fecha_firma.strftime("%d/%m/%Y %H:%M") if asistente.fecha_firma else "",
        }
        for asistente in reunion.asistentes
    ]
    contenido = generar_acta_pdf(
        numero=numero,
        establecimiento_nombre=establecimiento.nombre if establecimiento else "Establecimiento",
        anio_escolar=anio.anio if anio else None,
        plan_nombre=plan.nombre,
        plan_vinculo=plan.vinculo_plan_estrategico,
        fecha=reunion.fecha.strftime("%d/%m/%Y"),
        hora_inicio=reunion.hora_inicio,
        hora_termino=reunion.hora_termino,
        lugar=reunion.lugar,
        temario=reunion.temario,
        acuerdos=reunion.acuerdos,
        asistentes=asistentes,
    )
    registrar_evento_sesion(
        db,
        request,
        accion="DESCARGÓ",
        modulo_codigo="PLANES_LOCALES",
        descripcion=f"Descargó acta {numero} en PDF",
    )
    db.commit()
    return Response(
        content=contenido,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{numero}.pdf"'},
    )
