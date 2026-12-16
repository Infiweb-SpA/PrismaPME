from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.models.core_auth import Usuario, UsuarioEstablecimientoRol


def get_user_by_email(db: Session, email: str) -> Usuario | None:
    return db.query(Usuario).filter(Usuario.email == email).first()


def authenticate(db: Session, email: str, password: str) -> Usuario | None:
    user = get_user_by_email(db, email)
    if user is None or not user.activo:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def get_user_role_for_establecimiento(db: Session, user_id: int, establecimiento_id: int):
    return (
        db.query(UsuarioEstablecimientoRol)
        .filter(
            UsuarioEstablecimientoRol.usuario_id == user_id,
            UsuarioEstablecimientoRol.establecimiento_id == establecimiento_id,
        )
        .first()
    )
