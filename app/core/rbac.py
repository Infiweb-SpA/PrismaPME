from dataclasses import dataclass
from typing import Any

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.core_auth import (
    AnioEscolar,
    EstadoAnio,
    ModuloSistema,
    Rol,
    RolModuloPermiso,
    Usuario,
    UsuarioEstablecimientoRol,
)


@dataclass
class Contexto:
    establecimiento_id: int
    anio_escolar_id: int


def get_current_user(request: Request, db: Session = Depends(get_db)) -> Usuario:
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="No autenticado")
    user = db.get(Usuario, user_id)
    if user is None or not user.activo:
        request.session.clear()
        raise HTTPException(status_code=401, detail="No autenticado")
    return user


def get_context(request: Request) -> Contexto:
    est = request.session.get("establecimiento_id")
    anio = request.session.get("anio_escolar_id")
    if est is None or anio is None:
        raise HTTPException(status_code=403, detail="Contexto institucional no seleccionado")
    return Contexto(establecimiento_id=int(est), anio_escolar_id=int(anio))


def get_user_role_asignacion(db: Session, user_id: int, establecimiento_id: int):
    return (
        db.query(UsuarioEstablecimientoRol)
        .filter(
            UsuarioEstablecimientoRol.usuario_id == user_id,
            UsuarioEstablecimientoRol.establecimiento_id == establecimiento_id,
        )
        .first()
    )


def es_super_admin(db: Session, user_id: int) -> bool:
    """Indica si el usuario tiene asignado algun rol marcado como Super Admin."""
    return (
        db.query(UsuarioEstablecimientoRol)
        .join(Rol, UsuarioEstablecimientoRol.rol_id == Rol.id)
        .filter(
            UsuarioEstablecimientoRol.usuario_id == user_id,
            Rol.es_super_admin.is_(True),
        )
        .first()
        is not None
    )


def nivel_permiso(
    db: Session,
    user: Usuario,
    establecimiento_id: int,
    anio_escolar_id: int,
    modulo_codigo: str,
) -> int:
    asig = get_user_role_asignacion(db, user.id, establecimiento_id)
    if asig is None:
        return 0
    rol = asig.rol
    if rol.es_super_admin and modulo_codigo != "ADMIN_RBAC":
        # super admin has 0 in operational modules by matrix; rely on matrix anyway
        pass
    modulo = db.query(ModuloSistema).filter(ModuloSistema.codigo == modulo_codigo).first()
    if modulo is None:
        return 0
    perm = (
        db.query(RolModuloPermiso)
        .filter(
            RolModuloPermiso.rol_id == rol.id,
            RolModuloPermiso.establecimiento_id == establecimiento_id,
            RolModuloPermiso.modulo_id == modulo.id,
        )
        .first()
    )
    nivel = perm.nivel if perm else 0
    # year closed degradation
    anio = db.get(AnioEscolar, anio_escolar_id)
    if anio is not None and anio.estado == EstadoAnio.CERRADO and nivel == 2:
        nivel = 1
    return nivel


def require_module_permission(modulo_codigo: str, min_level: int = 1):
    def dependency(
        request: Request,
        db: Session = Depends(get_db),
        user: Usuario = Depends(get_current_user),
    ):
        ctx: Contexto | None
        try:
            ctx = get_context(request)
        except HTTPException:
            if modulo_codigo == "ADMIN_RBAC" and es_super_admin(db, user.id):
                ctx = None
                n = 2
            else:
                raise
        else:
            n = nivel_permiso(db, user, ctx.establecimiento_id, ctx.anio_escolar_id, modulo_codigo)
        if n < min_level:
            raise HTTPException(status_code=403, detail="Sin permiso para este modulo")
        return {"user": user, "contexto": ctx, "nivel": n, "db": db}

    return dependency


def modulos_para_sidebar(request: Request) -> list[dict]:
    from app.core.database import SessionLocal
    from app.models.core_auth import ModuloSistema

    user_id = request.session.get("user_id")
    est_id = request.session.get("establecimiento_id")
    anio_id = request.session.get("anio_escolar_id")
    if not user_id:
        return []
    db = SessionLocal()
    try:
        from app.models.core_auth import Usuario

        user = db.get(Usuario, user_id)
        if user is None or not user.activo:
            return []
        if not est_id or not anio_id:
            if not es_super_admin(db, user.id):
                return []
            modulo_admin = db.query(ModuloSistema).filter(ModuloSistema.codigo == "ADMIN_RBAC").first()
            if modulo_admin is None or not modulo_admin.activo:
                return []
            return [
                {
                    "codigo": modulo_admin.codigo,
                    "nombre": modulo_admin.nombre_visible,
                    "ruta": modulo_admin.ruta_base,
                    "nivel": 2,
                }
            ]
        asig = get_user_role_asignacion(db, user.id, int(est_id))
        if asig is None:
            return []
        rol = asig.rol
        AnioEscolarCls = __import__("app.models.core_auth", fromlist=["AnioEscolar"]).AnioEscolar
        anio = db.get(AnioEscolarCls, int(anio_id))
        cerrado = False
        if anio is not None:
            estado = anio.estado
            estado_val = estado.value if hasattr(estado, "value") else estado
            cerrado = estado_val == "CERRADO"
        modulos = db.query(ModuloSistema).filter(ModuloSistema.activo).order_by(ModuloSistema.orden).all()  # noqa: E712
        out = []
        for m in modulos:
            # PRESUPUESTO es un permiso transversal (montos/gastos), sin item en la sidebar.
            if m.codigo == "PRESUPUESTO":
                continue
            perm = (
                db.query(RolModuloPermiso)
                .filter(
                    RolModuloPermiso.rol_id == rol.id,
                    RolModuloPermiso.establecimiento_id == int(est_id),
                    RolModuloPermiso.modulo_id == m.id,
                )
                .first()
            )
            nivel = perm.nivel if perm else 0
            if cerrado and nivel == 2:
                nivel = 1
            if nivel >= 1:
                out.append(
                    {
                        "codigo": m.codigo,
                        "nombre": m.nombre_visible,
                        "ruta": m.ruta_base,
                        "nivel": nivel,
                    }
                )
        return out
    except Exception:  # noqa: BLE001
        return []
    finally:
        db.close()


def _layout_info(request: Request) -> dict[str, Any]:
    """Datos del usuario y contexto institucional para el shell (sidebar y top header)."""
    from app.core.database import SessionLocal
    from app.models.core_auth import AnioEscolar, Establecimiento, Usuario, UsuarioEstablecimientoRol

    empty: dict[str, Any] = {"user": None, "establecimiento": None, "anio": None, "establecimientos": [], "anios": []}
    user_id = request.session.get("user_id")
    est_id = request.session.get("establecimiento_id")
    anio_id = request.session.get("anio_escolar_id")
    if not user_id:
        return empty
    db = SessionLocal()
    try:
        user = db.get(Usuario, user_id)
        if user is None or not user.activo:
            return empty
        asigs = db.query(UsuarioEstablecimientoRol).filter(UsuarioEstablecimientoRol.usuario_id == user.id).all()
        ests = sorted(
            (a.establecimiento for a in asigs if a.establecimiento is not None),
            key=lambda e: e.nombre,
        )
        est = db.get(Establecimiento, int(est_id)) if est_id else None
        anio = db.get(AnioEscolar, int(anio_id)) if anio_id else None
        rol = None
        if est_id:
            for a in asigs:
                if a.establecimiento_id == int(est_id):
                    rol = a.rol.nombre if a.rol is not None else None
                    break
        else:
            for a in asigs:
                if a.rol is not None and a.rol.es_super_admin:
                    rol = a.rol.nombre
                    break
        anios = []
        if est is not None:
            anios = (
                db.query(AnioEscolar)
                .filter(AnioEscolar.establecimiento_id == est.id)
                .order_by(AnioEscolar.anio.desc())
                .all()
            )
        estado_labels: dict[str, str] = {
            "PLANIFICACION": "Planificación",
            "ACTIVO": "Activo",
            "CERRADO": "Cerrado",
        }
        estado_anio: str | None = None
        if anio is not None:
            raw_estado = anio.estado.value if hasattr(anio.estado, "value") else anio.estado
            estado_anio = str(raw_estado)
        estado_label = estado_labels.get(estado_anio, estado_anio) if estado_anio is not None else None
        return {
            "user": {"nombre": user.nombre, "email": user.email, "rol": rol},
            "establecimiento": {"id": est.id, "nombre": est.nombre, "rbd": est.rbd} if est else None,
            "anio": (
                {
                    "id": anio.id,
                    "anio": anio.anio,
                    "estado": estado_anio,
                    "estado_label": estado_label,
                }
                if anio
                else None
            ),
            "establecimientos": [{"id": e.id, "nombre": e.nombre} for e in ests],
            "anios": [
                {
                    "id": a.id,
                    "anio": a.anio,
                    "estado": a.estado.value if hasattr(a.estado, "value") else a.estado,
                }
                for a in anios
            ],
        }
    except Exception:  # noqa: BLE001
        return empty
    finally:
        db.close()


def sidebar_context(request: Request) -> dict:
    return {
        "sidebar_modules": modulos_para_sidebar(request),
        "csrf_token": request.session.get("csrf_token", ""),
        "layout": _layout_info(request),
    }
