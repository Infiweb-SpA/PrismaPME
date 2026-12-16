import csv
import io
from datetime import datetime
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.rbac import require_module_permission
from app.core.security import constant_time_compare, hash_password, new_csrf_token
from app.models.auditoria import AuditoriaEvento
from app.models.core_auth import (
    AnioEscolar,
    Establecimiento,
    ModuloSistema,
    Rol,
    RolModuloPermiso,
    Usuario,
    UsuarioEstablecimientoRol,
)
from app.services.audit_service import registrar_evento_sesion

router = APIRouter(prefix="/admin", tags=["admin"])

admin_read = require_module_permission("ADMIN_RBAC", 1)
admin_write = require_module_permission("ADMIN_RBAC", 2)


def _t(request):
    return request.app.state.templates


# ---------- Dashboard ----------
@router.get("")
def dashboard(request: Request, dep=Depends(admin_read), db: Session = Depends(get_db)):
    return _t(request).TemplateResponse(
        request,
        "admin/dashboard.html",
        {
            "request": request,
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


# ---------- Establecimientos ----------
@router.get("/establecimientos")
def list_establecimientos(request: Request, dep=Depends(admin_read), db: Session = Depends(get_db)):
    items = db.query(Establecimiento).order_by(Establecimiento.nombre).all()
    return _t(request).TemplateResponse(
        request,
        "admin/establecimientos_list.html",
        {
            "request": request,
            "items": items,
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


@router.get("/establecimientos/nuevo")
def new_establecimiento(request: Request, dep=Depends(admin_write)):
    return _t(request).TemplateResponse(
        request,
        "admin/establecimiento_form.html",
        {
            "request": request,
            "item": None,
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


@router.post("/establecimientos")
def create_establecimiento(
    request: Request,
    rbd: str = Form(...),
    rut_base: str = Form(""),
    nombre: str = Form(...),
    sostenedor: str = Form(""),
    estado: str = Form("ACTIVO"),
    csrf_token: str = Form(...),
    dep=Depends(admin_write),
    db: Session = Depends(get_db),
):
    if not constant_time_compare(request.session.get("csrf_token", ""), csrf_token):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    est = Establecimiento(
        rbd=rbd,
        rut_base=rut_base or None,
        nombre=nombre,
        sostenedor=sostenedor or None,
        estado=estado,
    )
    db.add(est)
    db.flush()
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="ADMIN_RBAC",
        descripcion=f"Creó el establecimiento {nombre} (RBD {rbd})",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url="/admin/establecimientos", status_code=303)


@router.get("/establecimientos/{eid}/editar")
def edit_establecimiento(request: Request, eid: int, dep=Depends(admin_write), db: Session = Depends(get_db)):
    item = db.get(Establecimiento, eid)
    if item is None:
        raise HTTPException(status_code=404)
    return _t(request).TemplateResponse(
        request,
        "admin/establecimiento_form.html",
        {
            "request": request,
            "item": item,
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


@router.post("/establecimientos/{eid}")
def update_establecimiento(
    request: Request,
    eid: int,
    rbd: str = Form(...),
    rut_base: str = Form(""),
    nombre: str = Form(...),
    sostenedor: str = Form(""),
    estado: str = Form("ACTIVO"),
    csrf_token: str = Form(...),
    dep=Depends(admin_write),
    db: Session = Depends(get_db),
):
    if not constant_time_compare(request.session.get("csrf_token", ""), csrf_token):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    item = db.get(Establecimiento, eid)
    if item is None:
        raise HTTPException(status_code=404)
    item.rbd = rbd
    item.rut_base = rut_base or None
    item.nombre = nombre
    item.sostenedor = sostenedor or None
    item.estado = estado
    registrar_evento_sesion(
        db,
        request,
        accion="EDITÓ",
        modulo_codigo="ADMIN_RBAC",
        descripcion=f"Editó el establecimiento {nombre} (RBD {rbd})",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url="/admin/establecimientos", status_code=303)


# ---------- Anios escolares ----------
@router.get("/anios")
def list_anios(request: Request, dep=Depends(admin_read), db: Session = Depends(get_db)):
    items = db.query(AnioEscolar).order_by(AnioEscolar.anio.desc()).all()
    establecimientos = db.query(Establecimiento).order_by(Establecimiento.nombre).all()
    return _t(request).TemplateResponse(
        request,
        "admin/anios_list.html",
        {
            "request": request,
            "items": items,
            "establecimientos": establecimientos,
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


@router.post("/anios")
def create_anio(
    request: Request,
    establecimiento_id: int = Form(...),
    anio: int = Form(...),
    estado: str = Form("PLANIFICACION"),
    duracion_ciclo_pme: int = Form(4),
    csrf_token: str = Form(...),
    dep=Depends(admin_write),
    db: Session = Depends(get_db),
):
    if not constant_time_compare(request.session.get("csrf_token", ""), csrf_token):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    a = AnioEscolar(
        establecimiento_id=establecimiento_id,
        anio=anio,
        estado=estado,
        duracion_ciclo_pme=duracion_ciclo_pme,
    )
    db.add(a)
    db.flush()
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="ADMIN_RBAC",
        descripcion=f"Creó el año escolar {anio}",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url="/admin/anios", status_code=303)


# ---------- Roles ----------
@router.get("/roles")
def list_roles(request: Request, dep=Depends(admin_read), db: Session = Depends(get_db)):
    items = db.query(Rol).order_by(Rol.nombre).all()
    modulos = db.query(ModuloSistema).order_by(ModuloSistema.orden).all()
    return _t(request).TemplateResponse(
        request,
        "admin/roles_list.html",
        {
            "request": request,
            "items": items,
            "modulos": modulos,
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


@router.get("/roles/nuevo")
def new_rol(request: Request, dep=Depends(admin_write)):
    return _t(request).TemplateResponse(
        request,
        "admin/rol_form.html",
        {
            "request": request,
            "item": None,
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


@router.post("/roles")
def create_rol(
    request: Request,
    nombre: str = Form(...),
    descripcion: str = Form(""),
    es_super_admin: str = Form(""),
    es_predefinido: str = Form(""),
    activo: str = Form("on"),
    csrf_token: str = Form(...),
    dep=Depends(admin_write),
    db: Session = Depends(get_db),
):
    if not constant_time_compare(request.session.get("csrf_token", ""), csrf_token):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    rol = Rol(
        nombre=nombre,
        descripcion=descripcion or None,
        es_super_admin=bool(es_super_admin),
        es_predefinido=bool(es_predefinido),
        activo=bool(activo),
    )
    db.add(rol)
    db.flush()
    # create empty permisos for all modules in every establishment
    modulos = db.query(ModuloSistema).all()
    establecimientos = db.query(Establecimiento).all()
    for est in establecimientos:
        for m in modulos:
            db.add(
                RolModuloPermiso(
                    rol_id=rol.id,
                    establecimiento_id=est.id,
                    modulo_id=m.id,
                    nivel=0,
                )
            )
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="ADMIN_RBAC",
        descripcion=f"Creó el rol {nombre}",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url=f"/admin/roles/{rol.id}/matriz", status_code=303)


def _establecimiento_matriz(db: Session, request: Request, establecimiento_id: int | None) -> Establecimiento | None:
    est = db.get(Establecimiento, establecimiento_id) if establecimiento_id is not None else None
    if est is None:
        sesion_est = request.session.get("establecimiento_id")
        if sesion_est:
            est = db.get(Establecimiento, int(sesion_est))
    if est is None:
        est = db.query(Establecimiento).order_by(Establecimiento.nombre).first()
    return est


@router.get("/roles/{rid}/matriz")
def matriz_rol(
    request: Request,
    rid: int,
    establecimiento_id: int | None = None,
    dep=Depends(admin_read),
    db: Session = Depends(get_db),
):
    rol = db.get(Rol, rid)
    if rol is None:
        raise HTTPException(status_code=404)
    establecimientos = db.query(Establecimiento).order_by(Establecimiento.nombre).all()
    establecimiento = _establecimiento_matriz(db, request, establecimiento_id)
    modulos = db.query(ModuloSistema).order_by(ModuloSistema.orden).all()
    permisos: dict[int, int] = {}
    if establecimiento is not None:
        filas = (
            db.query(RolModuloPermiso)
            .filter(
                RolModuloPermiso.rol_id == rol.id,
                RolModuloPermiso.establecimiento_id == establecimiento.id,
            )
            .all()
        )
        permisos = {p.modulo_id: p.nivel for p in filas}
    rows = [{"modulo": m, "nivel": permisos.get(m.id, 0)} for m in modulos]
    return _t(request).TemplateResponse(
        request,
        "admin/rol_matriz.html",
        {
            "request": request,
            "rol": rol,
            "rows": rows,
            "establecimientos": establecimientos,
            "establecimiento": establecimiento,
            "guardado": request.query_params.get("guardado") == "1",
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


@router.post("/roles/{rid}/matriz")
async def save_matriz(
    request: Request,
    rid: int,
    dep=Depends(admin_write),
    db: Session = Depends(get_db),
):
    form = await request.form()
    csrf_token = form.get("csrf_token", "")
    if not constant_time_compare(request.session.get("csrf_token", ""), str(csrf_token)):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    rol = db.get(Rol, rid)
    if rol is None:
        raise HTTPException(status_code=404)
    raw_est = form.get("establecimiento_id")
    est_id = None
    if raw_est is not None:
        try:
            est_id = int(str(raw_est))
        except (TypeError, ValueError):
            est_id = None
    establecimiento = _establecimiento_matriz(db, request, est_id)
    if establecimiento is None:
        raise HTTPException(status_code=400, detail="No hay establecimientos registrados")

    modulos = db.query(ModuloSistema).order_by(ModuloSistema.orden).all()
    existentes = {
        p.modulo_id: p
        for p in db.query(RolModuloPermiso)
        .filter(
            RolModuloPermiso.rol_id == rol.id,
            RolModuloPermiso.establecimiento_id == establecimiento.id,
        )
        .all()
    }
    for m in modulos:
        val = form.get(f"nivel_{m.id}", "0")
        try:
            nivel = int(str(val))
        except (TypeError, ValueError):
            nivel = 0
        if nivel not in (0, 1, 2):
            nivel = 0
        perm = existentes.get(m.id)
        if perm is None:
            db.add(
                RolModuloPermiso(
                    rol_id=rol.id,
                    establecimiento_id=establecimiento.id,
                    modulo_id=m.id,
                    nivel=nivel,
                )
            )
        else:
            perm.nivel = nivel
    registrar_evento_sesion(
        db,
        request,
        accion="EDITÓ",
        modulo_codigo="ADMIN_RBAC",
        descripcion=(f"Actualizó la matriz de permisos del rol {rol.nombre} en {establecimiento.nombre}"),
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(
        url=f"/admin/roles/{rid}/matriz?establecimiento_id={establecimiento.id}&guardado=1",
        status_code=303,
    )


# ---------- Usuarios ----------
@router.get("/usuarios")
def listar_usuarios(
    request: Request,
    q: str | None = None,
    establecimiento_id: str | None = None,
    page: str | None = None,
    dep=Depends(admin_read),
    db: Session = Depends(get_db),
):
    por_pagina = 10
    est_id: int | None = None
    if establecimiento_id and establecimiento_id.strip():
        try:
            est_id = int(establecimiento_id)
        except ValueError:
            est_id = None
    try:
        pagina = max(1, int(page or 1))
    except (TypeError, ValueError):
        pagina = 1

    base = db.query(Usuario)
    if q and q.strip():
        termino = f"%{q.strip()}%"
        base = base.filter(or_(Usuario.nombre.ilike(termino), Usuario.email.ilike(termino)))
    if est_id:
        base = base.filter(
            Usuario.id.in_(
                select(UsuarioEstablecimientoRol.usuario_id).where(
                    UsuarioEstablecimientoRol.establecimiento_id == est_id
                )
            )
        )

    total = base.count()
    total_paginas = max(1, (total + por_pagina - 1) // por_pagina)
    if pagina > total_paginas:
        pagina = total_paginas

    usuarios = (
        base.options(
            joinedload(Usuario.asignaciones).joinedload(UsuarioEstablecimientoRol.establecimiento),
            joinedload(Usuario.asignaciones).joinedload(UsuarioEstablecimientoRol.rol),
        )
        .order_by(Usuario.nombre, Usuario.id)
        .offset((pagina - 1) * por_pagina)
        .limit(por_pagina)
        .all()
    )
    establecimientos = db.query(Establecimiento).order_by(Establecimiento.nombre).all()

    def _url_pagina(numero: int) -> str:
        params: dict[str, object] = {"page": numero}
        if q and q.strip():
            params["q"] = q.strip()
        if est_id:
            params["establecimiento_id"] = est_id
        return "/admin/usuarios?" + urlencode(params)

    inicio_ventana = max(1, pagina - 2)
    fin_ventana = min(total_paginas, pagina + 2)
    paginas = [
        {"numero": numero, "url": _url_pagina(numero), "activa": numero == pagina}
        for numero in range(inicio_ventana, fin_ventana + 1)
    ]

    return _t(request).TemplateResponse(
        request,
        "admin/usuarios_list.html",
        {
            "request": request,
            "items": usuarios,
            "establecimientos": establecimientos,
            "filtros": {"q": q or "", "establecimiento_id": est_id},
            "paginacion": {
                "pagina": pagina,
                "total_paginas": total_paginas,
                "total": total,
                "por_pagina": por_pagina,
                "inicio": (pagina - 1) * por_pagina + 1 if total else 0,
                "fin": min(pagina * por_pagina, total),
                "anterior": _url_pagina(pagina - 1) if pagina > 1 else None,
                "siguiente": _url_pagina(pagina + 1) if pagina < total_paginas else None,
                "paginas": paginas,
            },
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


@router.get("/usuarios/nuevo")
def new_usuario(request: Request, dep=Depends(admin_write), db: Session = Depends(get_db)):
    establecimientos = db.query(Establecimiento).order_by(Establecimiento.nombre).all()
    roles = db.query(Rol).filter(Rol.activo == True).order_by(Rol.nombre).all()  # noqa: E712
    return _t(request).TemplateResponse(
        request,
        "admin/usuario_form.html",
        {
            "request": request,
            "item": None,
            "establecimientos": establecimientos,
            "roles": roles,
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


@router.post("/usuarios")
def create_usuario(
    request: Request,
    email: str = Form(...),
    nombre: str = Form(...),
    password: str = Form(...),
    activo: str = Form(""),
    establecimiento_id: int = Form(...),
    rol_id: int = Form(...),
    csrf_token: str = Form(...),
    dep=Depends(admin_write),
    db: Session = Depends(get_db),
):
    if not constant_time_compare(request.session.get("csrf_token", ""), csrf_token):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    activo_bool = activo in ("", "on", "1", "true")
    user = Usuario(email=email, nombre=nombre, password_hash=hash_password(password), activo=activo_bool)
    # activo checkbox handling: if "on" present
    db.add(user)
    db.flush()
    asig = UsuarioEstablecimientoRol(usuario_id=user.id, establecimiento_id=establecimiento_id, rol_id=rol_id)
    db.add(asig)
    registrar_evento_sesion(
        db,
        request,
        accion="CREÓ",
        modulo_codigo="ADMIN_RBAC",
        descripcion=f"Creó el usuario {email}",
    )
    db.commit()
    request.session["csrf_token"] = new_csrf_token()
    return RedirectResponse(url="/admin/usuarios", status_code=303)


# ---------- Logs de acceso ----------
@router.get("/logs")
def list_logs(request: Request, dep=Depends(admin_read), db: Session = Depends(get_db)):
    eventos = (
        db.query(AuditoriaEvento)
        .order_by(AuditoriaEvento.fecha_hora.desc(), AuditoriaEvento.id.desc())
        .limit(500)
        .all()
    )
    return _t(request).TemplateResponse(
        request,
        "admin/logs_list.html",
        {
            "request": request,
            "eventos": eventos,
            "csrf_token": request.session.get("csrf_token", ""),
        },
    )


@router.get("/logs/export")
def export_logs(request: Request, dep=Depends(admin_read), db: Session = Depends(get_db)):
    eventos = db.query(AuditoriaEvento).order_by(AuditoriaEvento.fecha_hora.desc(), AuditoriaEvento.id.desc()).all()
    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output)
    writer.writerow(
        [
            "Usuario",
            "Establecimiento",
            "Módulo",
            "Nivel de permiso",
            "Hora y fecha de acceso",
            "Acción realizada",
            "Descripción",
        ]
    )
    for ev in eventos:
        writer.writerow(
            [
                ev.usuario_nombre,
                ev.establecimiento_nombre or "",
                ev.modulo_nombre or "",
                "" if ev.nivel_permiso is None else ev.nivel_permiso,
                ev.fecha_hora.strftime("%d/%m/%Y %H:%M:%S"),
                ev.accion,
                ev.descripcion or "",
            ]
        )
    registrar_evento_sesion(
        db,
        request,
        accion="DESCARGÓ",
        modulo_codigo="ADMIN_RBAC",
        descripcion="Descargó reporte de logs de acceso",
    )
    db.commit()
    filename = f"logs_acceso_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        content=output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
