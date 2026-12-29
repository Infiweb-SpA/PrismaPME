from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import es_super_admin, get_context, nivel_permiso
from app.core.security import constant_time_compare, new_csrf_token
from app.core.session import start_session_activity
from app.models.core_auth import (
    AnioEscolar,
    Establecimiento,
    Rol,
    RolModuloPermiso,
    Usuario,
    UsuarioEstablecimientoRol,
)
from app.models.pme import PmeAccion, PmeEstandarSeleccionado, TallerGasto, TallerSalida
from app.models.talleres import PresupuestoAsignado
from app.services.audit_service import registrar_evento_sesion
from app.services.auth_service import authenticate, get_user_role_for_establecimiento

router = APIRouter()


def _templates(request: Request):
    return request.app.state.templates


def _render_login_error(request: Request, db: Session, mensaje: str, status_code: int = 400):
    establecimientos = (
        db.query(Establecimiento).filter(Establecimiento.estado == "ACTIVO").order_by(Establecimiento.nombre).all()
    )
    csrf = new_csrf_token()
    request.session["csrf_token"] = csrf
    return _templates(request).TemplateResponse(
        request,
        "auth/login.html",
        {
            "request": request,
            "csrf_token": csrf,
            "establecimientos": establecimientos,
            "anios": [],
            "error": mensaje,
            "expirada": False,
        },
        status_code=status_code,
    )


@router.get("/login")
def login_form(request: Request, db: Session = Depends(get_db)):
    csrf = new_csrf_token()
    request.session["csrf_token"] = csrf
    establecimientos = (
        db.query(Establecimiento).filter(Establecimiento.estado == "ACTIVO").order_by(Establecimiento.nombre).all()
    )
    # precompute anios per establecimiento not needed; load via query param later
    return _templates(request).TemplateResponse(
        request,
        "auth/login.html",
        {
            "request": request,
            "csrf_token": csrf,
            "establecimientos": establecimientos,
            "anios": [],
            "error": None,
            "expirada": request.query_params.get("expirada") == "1",
        },
    )


@router.get("/login/anios")
def login_anios(establecimiento_id: int, db: Session = Depends(get_db)):
    anios = (
        db.query(AnioEscolar)
        .filter(AnioEscolar.establecimiento_id == establecimiento_id)
        .order_by(AnioEscolar.anio.desc())
        .all()
    )
    return [
        {
            "id": a.id,
            "anio": a.anio,
            "estado": a.estado.value if hasattr(a.estado, "value") else a.estado,
        }
        for a in anios
    ]


@router.post("/login")
def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    establecimiento_id: str = Form(""),
    anio_escolar_id: str = Form(""),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    session_csrf = request.session.get("csrf_token", "")
    if not constant_time_compare(session_csrf, csrf_token):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    user = authenticate(db, email, password)
    if user is None:
        return _render_login_error(request, db, "Credenciales inválidas", status_code=401)

    est_raw = (establecimiento_id or "").strip()
    anio_raw = (anio_escolar_id or "").strip()
    if not est_raw and not anio_raw:
        if not es_super_admin(db, user.id):
            return _render_login_error(
                request,
                db,
                "Debe seleccionar establecimiento y año lectivo.",
                status_code=400,
            )
        request.session.clear()
        request.session["user_id"] = user.id
        request.session["csrf_token"] = new_csrf_token()
        start_session_activity(request)
        registrar_evento_sesion(
            db,
            request,
            accion="INGRESÓ",
            modulo_codigo="ADMIN_RBAC",
            descripcion="Ingreso de Super Admin sin contexto institucional",
        )
        db.commit()
        return RedirectResponse(url="/", status_code=303)

    if not est_raw or not anio_raw:
        return _render_login_error(
            request,
            db,
            "Debe seleccionar establecimiento y año lectivo.",
            status_code=400,
        )
    try:
        est_id = int(est_raw)
        anio_id = int(anio_raw)
    except ValueError:
        return _render_login_error(
            request,
            db,
            "Establecimiento o año escolar inválido.",
            status_code=400,
        )

    asig = get_user_role_for_establecimiento(db, user.id, est_id)
    if asig is None:
        raise HTTPException(status_code=403, detail="Sin acceso al establecimiento")
    anio = db.get(AnioEscolar, anio_id)
    if anio is None or anio.establecimiento_id != est_id:
        raise HTTPException(status_code=400, detail="Año escolar inválido")
    request.session.clear()
    request.session["user_id"] = user.id
    request.session["establecimiento_id"] = est_id
    request.session["anio_escolar_id"] = anio_id
    request.session["csrf_token"] = new_csrf_token()
    start_session_activity(request)
    registrar_evento_sesion(db, request, accion="INGRESÓ")
    db.commit()
    return RedirectResponse(url="/", status_code=303)


@router.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)


@router.post("/contexto")
def switch_context(
    request: Request,
    establecimiento_id: int = Form(...),
    anio_escolar_id: int = Form(...),
    csrf_token: str = Form(...),
    db: Session = Depends(get_db),
):
    user = None
    uid = request.session.get("user_id")
    if uid:
        user = db.get(Usuario, uid)
    if user is None:
        raise HTTPException(status_code=401)
    session_csrf = request.session.get("csrf_token", "")
    if not constant_time_compare(session_csrf, csrf_token):
        raise HTTPException(status_code=400, detail="CSRF invalido")
    asig = get_user_role_for_establecimiento(db, user.id, establecimiento_id)
    if asig is None:
        raise HTTPException(status_code=403, detail="Sin acceso al establecimiento")
    anio = db.get(AnioEscolar, anio_escolar_id)
    if anio is None or anio.establecimiento_id != establecimiento_id:
        raise HTTPException(status_code=400, detail="Anio escolar invalido")
    request.session["establecimiento_id"] = establecimiento_id
    request.session["anio_escolar_id"] = anio_escolar_id
    request.session["csrf_token"] = new_csrf_token()
    start_session_activity(request)
    return RedirectResponse(url="/", status_code=303)


@router.get("/")
def home(request: Request, db: Session = Depends(get_db)):
    user = None
    uid = request.session.get("user_id")
    if uid:
        user = db.get(Usuario, uid)
    if user is None or not user.activo:
        request.session.clear()
        return RedirectResponse(url="/login", status_code=303)
    ctx = None
    try:
        ctx = get_context(request)
    except HTTPException:
        ctx = None

    usuarios = db.query(Usuario).all()
    usuarios_total = len(usuarios)
    usuarios_activos = sum(1 for u in usuarios if u.activo)
    usuarios_inactivos = usuarios_total - usuarios_activos
    porcentaje_activos = round(usuarios_activos * 100 / usuarios_total) if usuarios_total else 0

    establecimientos = db.query(Establecimiento).all()
    establecimientos_total = len(establecimientos)
    establecimientos_activos = sum(1 for e in establecimientos if e.estado == "ACTIVO")

    anios = db.query(AnioEscolar).all()
    anios_total = len(anios)
    anios_activos = sum(1 for a in anios if (a.estado.value if hasattr(a.estado, "value") else a.estado) == "ACTIVO")

    roles = db.query(Rol).order_by(Rol.nombre).all()
    roles_total = len(roles)

    kpis = {
        "usuarios_total": usuarios_total,
        "usuarios_activos": usuarios_activos,
        "usuarios_inactivos": usuarios_inactivos,
        "porcentaje_usuarios_activos": porcentaje_activos,
        "establecimientos_total": establecimientos_total,
        "establecimientos_activos": establecimientos_activos,
        "anios_total": anios_total,
        "anios_activos": anios_activos,
        "roles_total": roles_total,
    }

    # Barras horizontales apiladas: permisos por rol segun nivel 0/1/2 en el establecimiento del contexto.
    colores_nivel = {"nivel2": "#10B981", "nivel1": "#38BDF8", "nivel0": "#F59E0B"}
    roles_permisos = []
    est_actual = ctx.establecimiento_id if ctx else request.session.get("establecimiento_id")
    est_actual_id = int(est_actual) if est_actual else None
    for rol in roles:
        filas_permisos = []
        if est_actual_id is not None:
            filas_permisos = (
                db.query(RolModuloPermiso)
                .filter(
                    RolModuloPermiso.rol_id == rol.id,
                    RolModuloPermiso.establecimiento_id == est_actual_id,
                )
                .all()
            )
        niveles = [int(p.nivel) for p in filas_permisos]
        total_niveles = len(niveles)
        if total_niveles == 0:
            continue
        c2 = niveles.count(2)
        c1 = niveles.count(1)
        c0 = niveles.count(0)
        w2 = c2 * 100 / total_niveles
        w1 = c1 * 100 / total_niveles
        w0 = c0 * 100 / total_niveles
        roles_permisos.append(
            {
                "nombre": rol.nombre,
                "segmentos": [
                    {"x": 0, "w": w2, "color": colores_nivel["nivel2"]},
                    {"x": w2, "w": w1, "color": colores_nivel["nivel1"]},
                    {"x": w2 + w1, "w": w0, "color": colores_nivel["nivel0"]},
                ],
            }
        )

    # Donut: distribucion de usuarios por rol.
    usuarios_por_rol: dict[int, set[int]] = {}
    for asig in db.query(UsuarioEstablecimientoRol).all():
        usuarios_por_rol.setdefault(asig.rol_id, set()).add(asig.usuario_id)
    paleta = ["#2563EB", "#38BDF8", "#10B981", "#F59E0B", "#EF4444", "#1D4ED8", "#0F172A"]
    distribucion = []
    total_asignaciones = sum(len(v) for v in usuarios_por_rol.values())
    acumulado = 0.0
    for indice, rol in enumerate(roles):
        cantidad = len(usuarios_por_rol.get(rol.id, set()))
        if cantidad == 0:
            continue
        pct = cantidad * 100 / total_asignaciones if total_asignaciones else 0
        distribucion.append(
            {
                "nombre": rol.nombre,
                "cantidad": cantidad,
                "porcentaje": round(pct),
                "color": paleta[indice % len(paleta)],
                "dash": round(pct, 2),
                "offset": round(-acumulado, 2),
            }
        )
        acumulado += pct

    # Presupuesto (seccion del Inicio): visible/editable segun nivel PRESUPUESTO del rol.
    presupuesto_nivel = 0
    presupuesto_monto_total: int | None = None
    presupuesto_talleres_total = 0
    presupuesto_gastado_total = 0
    if ctx is not None:
        presupuesto_nivel = nivel_permiso(db, user, ctx.establecimiento_id, ctx.anio_escolar_id, "PRESUPUESTO")
        if presupuesto_nivel >= 1:
            asignado = (
                db.query(PresupuestoAsignado)
                .filter(
                    PresupuestoAsignado.establecimiento_id == ctx.establecimiento_id,
                    PresupuestoAsignado.anio_escolar_id == ctx.anio_escolar_id,
                )
                .first()
            )
            presupuesto_monto_total = asignado.monto_total if asignado else None
            filas_presupuesto_talleres = (
                db.query(TallerSalida.presupuesto_asignado)
                .join(PmeAccion, TallerSalida.pme_accion_id == PmeAccion.id)
                .join(PmeEstandarSeleccionado, PmeAccion.estandar_seleccionado_id == PmeEstandarSeleccionado.id)
                .filter(
                    PmeEstandarSeleccionado.establecimiento_id == ctx.establecimiento_id,
                    PmeEstandarSeleccionado.anio_escolar_id == ctx.anio_escolar_id,
                    TallerSalida.presupuesto_asignado.isnot(None),
                )
                .all()
            )
            presupuesto_talleres_total = sum(fila[0] or 0 for fila in filas_presupuesto_talleres)
            filas_gastos = (
                db.query(TallerGasto.monto)
                .join(TallerSalida, TallerGasto.taller_id == TallerSalida.id)
                .join(PmeAccion, TallerSalida.pme_accion_id == PmeAccion.id)
                .join(PmeEstandarSeleccionado, PmeAccion.estandar_seleccionado_id == PmeEstandarSeleccionado.id)
                .filter(
                    PmeEstandarSeleccionado.establecimiento_id == ctx.establecimiento_id,
                    PmeEstandarSeleccionado.anio_escolar_id == ctx.anio_escolar_id,
                )
                .all()
            )
            presupuesto_gastado_total = sum(fila[0] or 0 for fila in filas_gastos)

    return _templates(request).TemplateResponse(
        request,
        "home.html",
        {
            "request": request,
            "user": user,
            "contexto": ctx,
            "kpis": kpis,
            "roles_permisos": roles_permisos,
            "distribucion_roles": distribucion,
            "distribucion_total": total_asignaciones,
            "presupuesto_nivel": presupuesto_nivel,
            "presupuesto_monto_total": presupuesto_monto_total,
            "presupuesto_talleres_total": presupuesto_talleres_total,
            "presupuesto_gastado_total": presupuesto_gastado_total,
            "presupuesto_error": request.query_params.get("presupuesto_error") == "1",
            "guardado": request.query_params.get("guardado") == "1",
        },
    )
