from sqlalchemy.orm import Session

from app.models.core_auth import ModuloSistema

MODULOS = [
    ("ADMIN_RBAC", "Accesos y Roles", "/admin", 0),
    ("NOMINA", "Nómina (Appoderado)", "/nomina", 1),
    ("EVALUAR_PME", "Evaluar (PME)", "/evaluar", 2),
    ("DIA_HITOS", "DIA e Hitos", "/dia", 3),
    ("PLANES_LOCALES", "Planes Locales y Actas", "/planes-locales", 4),
    ("TALLERES_EVAL", "Talleres e Instrumentos", "/talleres", 5),
    ("REPORTES_COMP", "Reportes y Comparativas", "/reportes", 6),
    ("PRESUPUESTO", "Presupuesto y Gastos", "/", 7),
]


def seed_modulos(db: Session) -> None:
    for codigo, nombre, ruta, orden in MODULOS:
        existing = db.query(ModuloSistema).filter(ModuloSistema.codigo == codigo).first()
        if existing is None:
            db.add(ModuloSistema(codigo=codigo, nombre_visible=nombre, ruta_base=ruta, orden=orden, activo=True))
        else:
            existing.nombre_visible = nombre
            existing.ruta_base = ruta
            existing.orden = orden
            existing.activo = True
    db.commit()


if __name__ == "__main__":
    from app.core.database import SessionLocal

    db = SessionLocal()
    try:
        seed_modulos(db)
        print("Modulos sembrados.")
    finally:
        db.close()
