# Credenciales de acceso — Prisma PME (demo)

Las cuentas se crean con `python -m app.seeds.seed_demo` (también se ejecuta automáticamente al levantar con `run.py` cuando la base está vacía). Clave común para todas: **`admin123`**.

## Contexto de ingreso

- Establecimiento: **Liceo Demo** (RBD `12345678-9`)
- Año lectivo: **2026** (estado ACTIVO)
- Duración ciclo PME: 4 años

## Cuentas por rol

| Rol | Correo | Nombre visible |
| :--- | :--- | :--- |
| Super Admin | `admin@pme.cl` | Super Admin Demo |
| Sostenedor | `sostenedor@pme.cl` | Sostenedor Demo |
| Director / Equipo Directivo | `director@pme.cl` | Director Demo |
| UTP | `utp@pme.cl` | UTP Demo |
| Docente / Profesor Jefe | `docente@pme.cl` | Docente Demo |
| Convivencia / Psicosocial | `convivencia@pme.cl` | Convivencia Demo |
| Coordinador SEP | `sep@pme.cl` | Coordinador SEP Demo |

## Notas

- El **Super Admin** puede ingresar sin establecimiento ni año lectivo (enviar ambos campos vacíos); en ese modo solo ve el módulo `ADMIN_RBAC`.
- Los demás roles exigen seleccionar establecimiento y año lectivo en el login.
- El año 2026 está ACTIVO; si se marca como CERRADO, los permisos de escritura (nivel 2) se degradan automáticamente a solo lectura (nivel 1).
- Clave común demo: `admin123`. Cambiar en producción.