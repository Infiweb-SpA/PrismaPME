from sqlalchemy.orm import Session

from app.models.core_auth import Establecimiento, ModuloSistema, Rol, RolModuloPermiso

MATRIZ = {
    "Super Admin": {
        "ADMIN_RBAC": 2,
        "NOMINA": 0,
        "EVALUAR_PME": 0,
        "DIA_HITOS": 0,
        "PLANES_LOCALES": 0,
        "TALLERES_EVAL": 0,
        "REPORTES_COMP": 0,
        "PRESUPUESTO": 0,
    },
    "Sostenedor": {
        "ADMIN_RBAC": 0,
        "NOMINA": 1,
        "EVALUAR_PME": 2,
        "DIA_HITOS": 1,
        "PLANES_LOCALES": 1,
        "TALLERES_EVAL": 1,
        "REPORTES_COMP": 1,
        "PRESUPUESTO": 1,
    },
    "Director / Equipo Directivo": {
        "ADMIN_RBAC": 0,
        "NOMINA": 1,
        "EVALUAR_PME": 2,
        "DIA_HITOS": 1,
        "PLANES_LOCALES": 2,
        "TALLERES_EVAL": 1,
        "REPORTES_COMP": 2,
        "PRESUPUESTO": 2,
    },
    "UTP": {
        "ADMIN_RBAC": 0,
        "NOMINA": 2,
        "EVALUAR_PME": 2,
        "DIA_HITOS": 2,
        "PLANES_LOCALES": 2,
        "TALLERES_EVAL": 2,
        "REPORTES_COMP": 2,
        "PRESUPUESTO": 1,
    },
    "Docente / Profesor Jefe": {
        "ADMIN_RBAC": 0,
        "NOMINA": 1,
        "EVALUAR_PME": 1,
        "DIA_HITOS": 2,
        "PLANES_LOCALES": 1,
        "TALLERES_EVAL": 2,
        "REPORTES_COMP": 1,
        "PRESUPUESTO": 0,
    },
    "Convivencia / Psicosocial": {
        "ADMIN_RBAC": 0,
        "NOMINA": 1,
        "EVALUAR_PME": 1,
        "DIA_HITOS": 1,
        "PLANES_LOCALES": 2,
        "TALLERES_EVAL": 1,
        "REPORTES_COMP": 1,
        "PRESUPUESTO": 0,
    },
    "Coordinador SEP": {
        "ADMIN_RBAC": 0,
        "NOMINA": 1,
        "EVALUAR_PME": 2,
        "DIA_HITOS": 1,
        "PLANES_LOCALES": 1,
        "TALLERES_EVAL": 1,
        "REPORTES_COMP": 1,
        "PRESUPUESTO": 2,
    },
}

SUPER_ADMIN_NAME = "Super Admin"


def seed_roles_base(db: Session) -> None:
    modulos = {m.codigo: m for m in db.query(ModuloSistema).all()}

    roles: dict[str, Rol] = {}
    for nombre in MATRIZ:
        rol = db.query(Rol).filter(Rol.nombre == nombre).first()
        if rol is None:
            rol = Rol(
                nombre=nombre,
                descripcion="Rol base precargado (editable).",
                es_super_admin=(nombre == SUPER_ADMIN_NAME),
                es_predefinido=True,
                activo=True,
            )
            db.add(rol)
            db.flush()
        roles[nombre] = rol

    establecimientos = db.query(Establecimiento).order_by(Establecimiento.id).all()
    for establecimiento in establecimientos:
        for nombre, niveles in MATRIZ.items():
            rol = roles[nombre]
            for codigo, nivel in niveles.items():
                m = modulos.get(codigo)
                if m is None:
                    continue
                perm = (
                    db.query(RolModuloPermiso)
                    .filter(
                        RolModuloPermiso.rol_id == rol.id,
                        RolModuloPermiso.establecimiento_id == establecimiento.id,
                        RolModuloPermiso.modulo_id == m.id,
                    )
                    .first()
                )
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
    db.commit()


if __name__ == "__main__":
    from app.core.database import SessionLocal
    from app.seeds.seed_modulos import seed_modulos

    db = SessionLocal()
    try:
        seed_modulos(db)
        seed_roles_base(db)
        print("Roles base sembrados.")
    finally:
        db.close()
