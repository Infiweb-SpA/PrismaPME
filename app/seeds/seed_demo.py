from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.core_auth import (
    AnioEscolar,
    Establecimiento,
    EstadoAnio,
    Rol,
    Usuario,
    UsuarioEstablecimientoRol,
)

DEMO_PASSWORD = "admin123"
DEMO_USERS = [
    ("admin@pme.cl", "Super Admin Demo", "Super Admin"),
    ("sostenedor@pme.cl", "Sostenedor Demo", "Sostenedor"),
    ("director@pme.cl", "Director Demo", "Director / Equipo Directivo"),
    ("utp@pme.cl", "UTP Demo", "UTP"),
    ("docente@pme.cl", "Docente Demo", "Docente / Profesor Jefe"),
    ("convivencia@pme.cl", "Convivencia Demo", "Convivencia / Psicosocial"),
    ("sep@pme.cl", "Coordinador SEP Demo", "Coordinador SEP"),
]


def seed_demo(db: Session) -> None:
    est = db.query(Establecimiento).filter(Establecimiento.rbd == "12345678-9").first()
    if est is None:
        est = Establecimiento(
            rbd="12345678-9",
            rut_base="76000000",
            nombre="Liceo Demo",
            sostenedor="Corporacion Demo",
            estado="ACTIVO",
        )
        db.add(est)
        db.flush()
    elif not est.rut_base:
        est.rut_base = "76000000"

    anio = db.query(AnioEscolar).filter(AnioEscolar.establecimiento_id == est.id, AnioEscolar.anio == 2026).first()
    if anio is None:
        anio = AnioEscolar(establecimiento_id=est.id, anio=2026, estado=EstadoAnio.ACTIVO, duracion_ciclo_pme=4)
        db.add(anio)
        db.flush()

    rol_sa = db.query(Rol).filter(Rol.nombre == "Super Admin").first()
    if rol_sa is None:
        return

    # Asegura la matriz base de cada rol para el establecimiento recien creado/encontrado.
    from app.seeds.seed_roles_base import seed_roles_base

    seed_roles_base(db)

    demo_hash = hash_password(DEMO_PASSWORD)
    for email, nombre, rol_nombre in DEMO_USERS:
        rol = db.query(Rol).filter(Rol.nombre == rol_nombre).first()
        if rol is None:
            continue

        user = db.query(Usuario).filter(Usuario.email == email).first()
        if user is None and email == "admin@pme.cl":
            legacy = db.query(Usuario).filter(Usuario.email == "superadmin@prismapme.cl").first()
            if legacy is not None:
                # Migra la cuenta demo creada con las credenciales anteriores.
                legacy.email = email
                legacy.password_hash = demo_hash
                user = legacy
            else:
                user = Usuario(email=email, nombre=nombre, password_hash=demo_hash, activo=True)
                db.add(user)
                db.flush()
        elif user is None:
            user = Usuario(email=email, nombre=nombre, password_hash=demo_hash, activo=True)
            db.add(user)
            db.flush()
        elif email == "admin@pme.cl" and (
            verify_password("admi123", user.password_hash) or verify_password("Admin1234!", user.password_hash)
        ):
            # Actualiza la clave demo de versiones anteriores.
            user.password_hash = demo_hash

        asig = (
            db.query(UsuarioEstablecimientoRol)
            .filter(
                UsuarioEstablecimientoRol.usuario_id == user.id,
                UsuarioEstablecimientoRol.establecimiento_id == est.id,
            )
            .first()
        )
        if asig is None:
            db.add(UsuarioEstablecimientoRol(usuario_id=user.id, establecimiento_id=est.id, rol_id=rol.id))
    db.commit()


if __name__ == "__main__":
    from app.core.database import SessionLocal
    from app.seeds.seed_buenas_practicas import seed_buenas_practicas
    from app.seeds.seed_estandares import seed_estandares
    from app.seeds.seed_modulos import seed_modulos
    from app.seeds.seed_roles_base import seed_roles_base

    db = SessionLocal()
    try:
        seed_modulos(db)
        seed_roles_base(db)
        seed_demo(db)
        seed_estandares(db)
        seed_buenas_practicas(db)
        cuentas = ", ".join(email for email, _, _ in DEMO_USERS)
        print(f"Demo sembrado. Usuarios: {cuentas}. Clave: {DEMO_PASSWORD}")
    finally:
        db.close()
