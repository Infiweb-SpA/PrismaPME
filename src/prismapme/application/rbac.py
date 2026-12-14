"""Motor RBAC: catálogo, asignaciones y resolución de permisos.

Denegación por defecto: si no hay asignación de rol en el establecimiento, el
conjunto de permisos es vacío y toda comprobación falla.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from prismapme.domain.seguridad.catalogo import (
    DESCRIPCIONES_ROL,
    MATRIZ_PERMISOS,
    PERMISOS,
    RolSistema,
)
from prismapme.errores import NoEncontrado
from prismapme.infrastructure.db.models import (
    Establecimiento,
    Permiso,
    Rol,
    RolPermiso,
    Usuario,
    UsuarioRolEstablecimiento,
)
from prismapme.infrastructure.db.unit_of_work import UnitOfWork


@dataclass(frozen=True)
class Asignacion:
    usuario_id: str
    nombre: str
    correo: str
    rol: str


def sembrar_catalogo(uow: UnitOfWork) -> None:
    """Crea permisos, roles y la matriz. Idempotente."""
    sesion = uow.requiere_sesion()

    permisos = {permiso.codigo: permiso for permiso in sesion.scalars(select(Permiso))}
    for codigo, descripcion in PERMISOS.items():
        if codigo not in permisos:
            permisos[codigo] = Permiso(codigo=codigo, descripcion=descripcion)
            sesion.add(permisos[codigo])
    sesion.flush()

    roles = {rol.nombre: rol for rol in sesion.scalars(select(Rol))}
    for rol_sistema in RolSistema:
        if rol_sistema.value not in roles:
            roles[rol_sistema.value] = Rol(
                nombre=rol_sistema.value,
                descripcion=DESCRIPCIONES_ROL[rol_sistema],
                es_sistema=True,
            )
            sesion.add(roles[rol_sistema.value])
    sesion.flush()

    existentes = {
        (vinculo.rol_id, vinculo.permiso_id)
        for vinculo in sesion.scalars(select(RolPermiso))
    }
    for rol_sistema, codigos in MATRIZ_PERMISOS.items():
        rol_id = roles[rol_sistema.value].id
        for codigo in codigos:
            clave = (rol_id, permisos[codigo].id)
            if clave not in existentes:
                sesion.add(RolPermiso(rol_id=clave[0], permiso_id=clave[1]))
    sesion.flush()


def rol_por_nombre(sesion: Session, nombre: str) -> Rol:
    encontrados = list(sesion.scalars(select(Rol).where(Rol.nombre == nombre)))
    if not encontrados:
        raise NoEncontrado(f"El rol '{nombre}' no existe.")
    return encontrados[0]


def asignar_rol(
    uow: UnitOfWork,
    *,
    usuario_id: str,
    rol_nombre: str,
    establecimiento_id: str,
) -> None:
    sesion = uow.requiere_sesion()

    if sesion.get(Usuario, usuario_id) is None:
        raise NoEncontrado("El usuario no existe.")
    if sesion.get(Establecimiento, establecimiento_id) is None:
        raise NoEncontrado("El establecimiento no existe.")

    rol = rol_por_nombre(sesion, rol_nombre)

    existente = sesion.scalars(
        select(UsuarioRolEstablecimiento).where(
            UsuarioRolEstablecimiento.usuario_id == usuario_id,
            UsuarioRolEstablecimiento.rol_id == rol.id,
            UsuarioRolEstablecimiento.establecimiento_id == establecimiento_id,
        )
    ).first()
    if existente is not None:
        return

    sesion.add(
        UsuarioRolEstablecimiento(
            usuario_id=usuario_id,
            rol_id=rol.id,
            establecimiento_id=establecimiento_id,
        )
    )
    sesion.flush()


def revocar_rol(
    uow: UnitOfWork,
    *,
    usuario_id: str,
    rol_nombre: str,
    establecimiento_id: str,
) -> None:
    sesion = uow.requiere_sesion()
    rol = rol_por_nombre(sesion, rol_nombre)

    asignacion = sesion.scalars(
        select(UsuarioRolEstablecimiento).where(
            UsuarioRolEstablecimiento.usuario_id == usuario_id,
            UsuarioRolEstablecimiento.rol_id == rol.id,
            UsuarioRolEstablecimiento.establecimiento_id == establecimiento_id,
        )
    ).first()
    if asignacion is None:
        return

    sesion.delete(asignacion)
    sesion.flush()


def asignaciones_de(uow: UnitOfWork, establecimiento_id: str) -> list[Asignacion]:
    sesion = uow.requiere_sesion()
    filas = sesion.execute(
        select(Usuario.id, Usuario.nombre, Usuario.correo, Rol.nombre)
        .join(UsuarioRolEstablecimiento, UsuarioRolEstablecimiento.usuario_id == Usuario.id)
        .join(Rol, Rol.id == UsuarioRolEstablecimiento.rol_id)
        .where(UsuarioRolEstablecimiento.establecimiento_id == establecimiento_id)
        .order_by(Usuario.nombre, Rol.nombre)
    )
    return [
        Asignacion(usuario_id=fila[0], nombre=fila[1], correo=fila[2], rol=fila[3])
        for fila in filas
    ]


def permisos_en(sesion: Session, usuario_id: str, establecimiento_id: str) -> set[str]:
    sentencia = (
        select(Permiso.codigo)
        .join(RolPermiso, RolPermiso.permiso_id == Permiso.id)
        .join(
            UsuarioRolEstablecimiento,
            UsuarioRolEstablecimiento.rol_id == RolPermiso.rol_id,
        )
        .where(UsuarioRolEstablecimiento.usuario_id == usuario_id)
        .where(UsuarioRolEstablecimiento.establecimiento_id == establecimiento_id)
        .distinct()
    )
    return set(sesion.scalars(sentencia))


def permisos_globales(sesion: Session, usuario_id: str) -> set[str]:
    """Unión de permisos del usuario en todos sus establecimientos."""
    sentencia = (
        select(Permiso.codigo)
        .join(RolPermiso, RolPermiso.permiso_id == Permiso.id)
        .join(
            UsuarioRolEstablecimiento,
            UsuarioRolEstablecimiento.rol_id == RolPermiso.rol_id,
        )
        .where(UsuarioRolEstablecimiento.usuario_id == usuario_id)
        .distinct()
    )
    return set(sesion.scalars(sentencia))


def establecimientos_autorizados(sesion: Session, usuario_id: str) -> set[str]:
    sentencia = (
        select(UsuarioRolEstablecimiento.establecimiento_id)
        .where(UsuarioRolEstablecimiento.usuario_id == usuario_id)
        .distinct()
    )
    return set(sesion.scalars(sentencia))
