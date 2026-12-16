# AGENTS.md — Prisma PME

Monolito server-side: **FastAPI + Jinja2 + SQLAlchemy 2 (sync) + Alembic + SQLite**. No hay React/Node/frontend SPA: la guía UI menciona `lucide-react`/`className`, pero aquí se implementa con macros Jinja2 y `class`. UI, docs y mensajes en español.

## Leer primero (están en la raíz, no en `docs/`)

- `sistema_de_diseno_y_reglas_ui_prisma_pme.md`: guía UI **estricta** (layout SaaS, paleta, tipografía, componentes, grids, tablas).
- `plan_de_desarrollo_y_lista_de_tareas_prisma_pme.md`: fases, estado y bitácora. **Al cerrar cada hito/fase:** marcar tareas, actualizar estado y agregar entrada en la bitácora (el usuario lo exige).
- `matriz_de_modulos_roles_dinamicos_y_permisos.md`: reglas RBAC 0/1/2 y roles base.
- Referencias visuales: `docs/imgs/banana.png` (estilo del panel) y `docs/imgs/00boseto_tabla_de_logs.png`.

## Comandos (PowerShell; usar el Python del venv)

```powershell
.\.venv\Scripts\python.exe run.py                 # dev: migra, siembra si BD vacía y levanta Uvicorn :8000 con --reload
.\.venv\Scripts\python.exe run.py --prod          # sin reload (no auto-siembra demo)
.\.venv\Scripts\python.exe -m app.seeds.seed_demo # seed idempotente (crea/actualiza cuentas demo)
.\.venv\Scripts\python.exe -m pytest -q "tests/test_logs.py::test_login_generates_audit_event_and_logs_page"
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe -m pytest -q --cov=app --cov-branch --cov-report=term-missing --cov-fail-under=90
```

CI (`.github/workflows/ci.yml`) corre en orden: `ruff check .` → `mypy` → pytest con cobertura `>=90` → migraciones reversibles (`upgrade head`, `check`, `downgrade base`, `upgrade head`) con `PRISMAPME_DATABASE_URL=sqlite:///./ci.sqlite3`. Reproducir antes de terminar.

Si falta `.venv`: `python -m venv .venv` y `.\.venv\Scripts\python.exe -m pip install -e ".[dev]"` (`run.py` instala solo dependencias base si crea el venv).

## Base de datos y migraciones

- `prismapme.db` (SQLite, ignorado por git) es la BD local; `run.py` la migra y marca automáticamente como `head` si detecta tablas creadas fuera de Alembic. `app/main.py` **no** hace `create_all`.
- Tras cambiar modelos: `alembic revision --autogenerate -m "..."`, revisar el archivo, aplicar `alembic upgrade head` y pasar `ruff check --fix` + `ruff format` a la migración generada (viola estilo de ruff y rompe CI si no se formatea).
- Todo modelo nuevo debe importarse en `app/models/__init__.py` y `alembic/env.py` para que autogenerate lo detecte.
- Config con prefijo `PRISMAPME_` (`app/core/config.py`, `get_settings()` cacheado con `lru_cache`; `.env.example`). Cambiar variables requiere reiniciar el proceso.
- Logs: tabla `auditoria_eventos` (`AuditoriaEvento`, `app/models/auditoria.py`). `registrar_evento_sesion(db, request, accion=..., modulo_codigo=...)` (`app/services/audit_service.py`) **agrega el evento a la sesión actual: el llamador debe hacer `db.commit()`**. Login (`INGRESÓ`), CRUD admin (`CREÓ`/`EDITÓ`), exportación (`DESCARGÓ`) e importación de nómina (`IMPORTÓ`) ya lo usan. Vista `/admin/logs` y CSV `/admin/logs/export` requieren permiso de lectura `ADMIN_RBAC`.
- Nómina (Fase 2): modelos en `app/models/nomina.py` (`Curso`, `Estudiante`, `Matricula`, `Apoderado`, `EstudianteApoderado`, `LogImportacionAppoderado`); importador idempotente CSV/XLSX en `app/services/appoderado_import.py` (requiere `openpyxl`); vistas `/nomina` (filtros) y `/nomina/importar` (nivel 2, año abierto, descarga de plantilla en `/nomina/importar/plantilla`). No existen rutas ni formularios de alta manual de cursos, estudiantes o apoderados: todo ingresa por archivo Appoderado.
- PME (Fase 3): modelos en `app/models/pme.py` (`CatalogoEstandar`, `CatalogoBuenaPractica`, `PmeEstandarSeleccionado`, `PmeAccion`, tablas puente y soporte inicial de `TallerSalida`, `PlanLocal`, `ReunionPlanLocal`, `DiaHito`); seeds `seed_estandares.py` (58 estándares D.S. 27/2020) y `seed_buenas_practicas.py` (8 prácticas base + `--csv`); wizard en `app/routers/evaluar.py` con `/evaluar/seleccion` (Paso 1) y `/evaluar/despliegue` (Paso 2, acciones y vínculos). Permisos `EVALUAR_PME` 1 lectura / 2 escritura. La creación/edición de acciones y vínculos se hace con POST y CSRF; al agregar nuevos campos a los modelos PME mantener el patrón de upsert/validación y auditoría.
- Fase 4 (Pilares de Apoyo): modelos `InstrumentoEvaluacion`/`TallerResultado` (`app/models/talleres.py`), `EscalaTramoLogro`/`DiaEvaluacion`/`DiaResultadoEstudiante` (`app/models/dia.py`) y `ReunionAsistente` (`app/models/planes_locales.py`); routers `app/routers/talleres.py` (`/talleres`), `planes_locales.py` (`/planes-locales`) y `dia.py` (`/dia`) montados en `app/main.py`. Permisos `TALLERES_EVAL`/`PLANES_LOCALES`/`DIA_HITOS` 1 lectura / 2 escritura. `TALLERES_EVAL`: crear talleres/salidas vinculados a acciones PME, instrumentos con validación UTP (`BORRADOR`/`VALIDADO`/`OBSERVADO`), resultados (nota, nivel, asistencia, habilidades JSON) y export CSV. `PLANES_LOCALES`: planes con vínculo opcional a acción PME y Plan Estratégico, reuniones restringidas a miércoles por `PRISMAPME_REUNIONES_SOLO_MIERCOLES` (`app/services/planes_locales_service.py`), asistentes/firmas y acta HTML/PDF (`app/services/report_service.py`, ReportLab). `DIA_HITOS`: 3 hitos con fechas y estándares PME vinculados, evaluaciones por curso/área/asignatura/estándar, resultados manuales e importación masiva CSV/XLSX (`app/services/dia_import.py`), escala de tramos configurable por establecimiento/año (defaults 1.0–3.9 Insuficiente, 4.0–4.7 Logrado, 4.8–5.4 Suficiente, 5.5–7.0 Cumplidor). `/evaluar/despliegue` mantiene meta, acciones PME y resúmenes de solo lectura con enlaces a esos módulos (sin formularios ni endpoints provisorios).

## RBAC y contexto

- Roles dinámicos + `rol_modulo_permisos` con nivel `0/1/2` por módulo **y establecimiento** (`rol_id`, `establecimiento_id`, `modulo_id` únicos); asignación por establecimiento en `usuario_establecimiento_rol`. La matriz `/admin/roles/{id}/matriz?establecimiento_id=...` edita los permisos de un establecimiento a la vez. Contexto obligatorio en sesión (`establecimiento_id`, `anio_escolar_id`).
- Año `CERRADO` degrada `2 → 1` en `nivel_permiso` y en la sidebar (`app/core/rbac.py`).
- Proteger rutas con `require_module_permission("CODIGO_MODULO", min_level)` (`admin_read=1`, `admin_write=2`). El Super Admin solo tiene nivel 2 en `ADMIN_RBAC` y 0 en módulos operativos.
- El Super Admin puede iniciar sesión **sin establecimiento ni año lectivo** (login envía `establecimiento_id=""` y `anio_escolar_id=""`); en ese modo `require_module_permission` permite solo `ADMIN_RBAC`, la sidebar muestra solo ese módulo y `layout` no tiene establecimiento/año. Los demás roles exigen ambos campos y una asignación válida.
- Módulos semilla en `app/seeds/seed_modulos.py` (`ADMIN_RBAC`, `NOMINA`, `EVALUAR_PME`, `DIA_HITOS`, `PLANES_LOCALES`, `TALLERES_EVAL`, `REPORTES_COMP`) y roles base en `seed_roles_base.py`. Nuevos módulos deben registrarse ahí, agregarse al mapa de íconos `nav_icon` en `base.html` y crear su plantilla/router.
- `sidebar_context` (context processor en `main.py`, implementado en `rbac.py`) entrega `sidebar_modules`, `csrf_token` y `layout` (usuario, establecimiento, año, establecimientos disponibles). `layout` puede ser vacío en tests: guardar siempre `{% if layout and ... %}`.

## Seguridad / sesiones

- Hashing Argon2id (`core/security.py`), CSRF por sesión: todo POST valida `csrf_token` contra `request.session["csrf_token"]` y luego rota el token con `new_csrf_token()`. Incluir siempre `<input type="hidden" name="csrf_token">`.
- Sesiones con `SessionMiddleware` firmada. En `app/main.py`, `session_inactivity_middleware` se declara **antes** de `app.add_middleware(SessionMiddleware, ...)`: el último middleware agregado queda más externo; si se invierte, `request.session` falla. Timeout de inactividad 30 min (`PRISMAPME_SESSION_IDLE_TIMEOUT_MINUTES`), guardado en `app/core/session.py`; redirige a `/login?expirada=1`.
- Login contextual: requiere establecimiento y año; `/login/anios?establecimiento_id=` alimenta el selector; cambio de contexto en `POST /contexto`.

## Cuentas demo y datos semilla

- `seed_demo.py` crea Liceo Demo (RBD `12345678-9`, año 2026 ACTIVO) y un usuario por rol: `admin@pme.cl` (Super Admin), `sostenedor@pme.cl`, `director@pme.cl`, `utp@pme.cl`, `docente@pme.cl`, `convivencia@pme.cl`, `sep@pme.cl`. Clave común: `admin123`. Migra automáticamente credenciales demo antiguas. Es idempotente: correrlo tras agregar roles/datos demo.

## Tests (quirks)

- `tests/conftest.py` fija `PRISMAPME_DATABASE_URL=sqlite:///test_prismapme.db` **antes** de importar `app` y borra el archivo al final de la sesión: no apuntar tests a `prismapme.db`.
- Fixtures: motor SQLite en memoria con `StaticPool`, override de `get_db`, `seed_modulos` + `seed_roles_base` + `seed_demo`. Algunos tests usan `SessionLocal` global contra la BD de test y crean/limpian sus propios datos.
- En tests de formularios, obtener el `csrf_token` con regex desde un GET, enviarlo en el POST y **volver a hacer GET antes del siguiente POST** (el token rota). `TestClient` sigue redirecciones por defecto; usar `follow_redirects=False` para verificar 303.
- Cobertura ramificada mínima 90% (actual ~96%); cualquier código nuevo debe quedar cubierto o romperá CI.

## UI / plantillas

- Layout en `app/templates/base.html` (sidebar `bg-[#0F172A] w-64`, header `h-16`, drawer móvil, selector de contexto, badges, perfil). Fuentes Inter/Plus Jakarta Sans y Tailwind vía CDN; **no agregar tooling Node/build sin pedirlo**.
- Macros reutilizables en `app/templates/_components.html`: `icon(name, cls)` (trazos Lucide; agregar nuevos paths al diccionario), `brand_logo`, `info(text)` (tooltip ⓘ funcional desde `/static/js/info.js`, obligatorio en campos de formulario) y `back_button(href, "Volver")` (obligatorio arriba a la izquierda en vistas administrativas). Iconos `w-4 h-4` en botones/navegación, `w-5 h-5` en encabezados de tarjeta.
- No usar estilos en línea (`style=`); para colores dinámicos en gráficos SVG usar atributos SVG (`fill`, `stroke`, `width`, `dasharray`). Tablas siempre dentro de `<div class="overflow-x-auto">`. Paleta y clases exactas en la guía UI.
- Assets propios en `app/static/` servidos en `/static/...` (logo `app/static/img/icon.png` es copia transparente de `docs/imgs/icon.png`).
- Login es plantilla independiente (`auth/login.html`) con layout de dos columnas; el resto extiende `base.html`.
- Acciones admin actuales registran auditoría: crear/editar establecimiento o año, crear rol, guardar matriz de permisos, crear usuario y exportar logs. Mantener el patrón al agregar acciones nuevas (p. ej. `ELIMINÓ`).

## Convenciones

- Código y nombres de módulos/roles en español sin tildes; textos visibles con tildes correctas.
- Python tipado; `mypy` revisa `app` (no exige anotar todos los defs pero sí evitar errores). Línea máxima 120.
- No hay README ni `docs/plan...`: los documentos vigentes están en la raíz del repo.
