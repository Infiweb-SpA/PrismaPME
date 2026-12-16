from fastapi import Request
from sqlalchemy.orm import Session

from app.models.auditoria import AuditoriaEvento
from app.models.core_auth import (
    Establecimiento,
    ModuloSistema,
    RolModuloPermiso,
    Usuario,
    UsuarioEstablecimientoRol,
)


def _resolver_contexto(db: Session, request: Request) -> tuple[Usuario | None, Establecimiento | None]:
    user_id = request.session.get("user_id")
    est_id = request.session.get("establecimiento_id")
    usuario = db.get(Usuario, int(user_id)) if user_id else None
    establecimiento = db.get(Establecimiento, int(est_id)) if est_id else None
    return usuario, establecimiento


def _nivel_permiso(
    db: Session,
    usuario: Usuario | None,
    establecimiento: Establecimiento | None,
    modulo_codigo: str | None,
) -> int | None:
    if usuario is None or establecimiento is None or not modulo_codigo:
        return None
    asig = (
        db.query(UsuarioEstablecimientoRol)
        .filter(
            UsuarioEstablecimientoRol.usuario_id == usuario.id,
            UsuarioEstablecimientoRol.establecimiento_id == establecimiento.id,
        )
        .first()
    )
    modulo = db.query(ModuloSistema).filter(ModuloSistema.codigo == modulo_codigo).first()
    if asig is None or modulo is None:
        return None
    perm = (
        db.query(RolModuloPermiso)
        .filter(
            RolModuloPermiso.rol_id == asig.rol_id,
            RolModuloPermiso.establecimiento_id == establecimiento.id,
            RolModuloPermiso.modulo_id == modulo.id,
        )
        .first()
    )
    return perm.nivel if perm else 0


def _primer_modulo_accesible(
    db: Session,
    usuario: Usuario | None,
    establecimiento: Establecimiento | None,
) -> str | None:
    if usuario is None or establecimiento is None:
        return None
    asig = (
        db.query(UsuarioEstablecimientoRol)
        .filter(
            UsuarioEstablecimientoRol.usuario_id == usuario.id,
            UsuarioEstablecimientoRol.establecimiento_id == establecimiento.id,
        )
        .first()
    )
    if asig is None:
        return None
    modulos = (
        db.query(ModuloSistema)
        .filter(ModuloSistema.activo)  # noqa: E712
        .order_by(ModuloSistema.orden)
        .all()
    )
    for modulo in modulos:
        perm = (
            db.query(RolModuloPermiso)
            .filter(
                RolModuloPermiso.rol_id == asig.rol_id,
                RolModuloPermiso.establecimiento_id == establecimiento.id,
                RolModuloPermiso.modulo_id == modulo.id,
            )
            .first()
        )
        if perm is not None and perm.nivel >= 1:
            return modulo.codigo
    return None


def registrar_evento_sesion(
    db: Session,
    request: Request,
    *,
    accion: str,
    modulo_codigo: str | None = None,
    descripcion: str | None = None,
) -> AuditoriaEvento | None:
    """Registra un evento de auditoria para el usuario autenticado en la sesion.

    El llamador debe hacer commit en la misma transaccion para persistir el evento.
    """
    try:
        usuario, establecimiento = _resolver_contexto(db, request)
        codigo = modulo_codigo or _primer_modulo_accesible(db, usuario, establecimiento)
        modulo = db.query(ModuloSistema).filter(ModuloSistema.codigo == codigo).first() if codigo else None
        nivel = _nivel_permiso(db, usuario, establecimiento, codigo)
        evento = AuditoriaEvento(
            usuario_id=usuario.id if usuario else None,
            usuario_nombre=usuario.nombre if usuario else "Sistema",
            usuario_email=usuario.email if usuario else None,
            establecimiento_id=establecimiento.id if establecimiento else None,
            establecimiento_nombre=establecimiento.nombre if establecimiento else None,
            modulo_codigo=codigo,
            modulo_nombre=modulo.nombre_visible if modulo else codigo,
            nivel_permiso=nivel,
            accion=accion,
            descripcion=descripcion,
        )
        db.add(evento)
        return evento
    except Exception:  # noqa: BLE001
        return None
