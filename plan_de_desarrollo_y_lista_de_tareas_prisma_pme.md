# Plan de Desarrollo y Lista de Tareas: Prisma PME (FastAPI + Jinja2)

> **Última actualización:** 16 de diciembre de 2026
> **Fase actual:** Fase 4 completada — siguiente: Fase 5 (Reportes, Comparativas, Trazabilidad y Cierre)
> **Guía UI obligatoria:** `sistema_de_diseno_y_reglas_ui_prisma_pme.md`

## Estado de avance

| Fase | Estado | Notas |
| :--- | :---: | :--- |
| Fase 1: Cimientos, Contexto Institucional y RBAC Dinámico | ✅ Completada | Implementada y probada (tareas 1.1 a 1.5). |
| Fase 2: Nómina e Ingesta Appoderado | ✅ Completada | Hitos 2.1, 2.2 y 2.3 implementados y probados. |
| Fase 3: Catálogos Base y Flujo "Evaluar" | ✅ Completada | Hitos 3.1, 3.2 y 3.3 implementados y probados. |
| Fase 4: Pilares de Apoyo (Talleres, Planes Locales, DIA) | ✅ Completada | Hitos 4.1, 4.2 y 4.3 implementados y probados. |
| Fase 5: Reportes, Comparativas, Trazabilidad y Cierre | ⏳ Pendiente | — |

### Decisiones y cambios respecto a la planificación inicial

- **Estructura:** paquete `app/` en la raíz del repositorio (no `prisma_pme/`), con `pyproject.toml`, `alembic/` y `tests/`.
- **Base de datos:** SQLAlchemy 2.0 en modo **sync**; IDs enteros autoincrementales; migraciones Alembic reversibles. `run.py` crea el `.venv` si no existe, aplica migraciones, siembra datos demo cuando la base está vacía y levanta Uvicorn (`--reload` por defecto, `--prod` sin recarga).
- **Sesiones y seguridad:** `SessionMiddleware` firmada (cookie `HttpOnly`, `SameSite=lax`), hashing Argon2id, CSRF por sesión y validación en todos los formularios. La sesión caduca tras **30 minutos de inactividad** (configurable con `PRISMAPME_SESSION_IDLE_TIMEOUT_MINUTES`), redirigiendo al login con aviso de sesión expirada; la última actividad se renueva con cada petición del usuario.
- **Frontend:** plantillas Jinja2 con Tailwind CSS vía CDN, tipografía Inter / Plus Jakarta Sans y guía estricta `docs/sistema_de_diseno_y_reglas_ui_prisma_pme.md` (referencia visual del panel: `docs/imgs/banana.png`). Layout SaaS con sidebar oscuro fijo (`bg-[#0F172A]`, `w-64`) y drawer móvil, top header blanco (`h-16`) con selector de establecimiento, badges de año/estado, buscador global y perfil de usuario. Iconografía Lucide mediante la macro `icon` (`w-4 h-4` en navegación/botones, `w-5 h-5` en encabezados de tarjeta), componente reutilizable `info` (tooltip funcional por clic y teclado) en todos los formularios, y macro `brand_logo` con la imagen transparente `docs/imgs/icon.png`.
- **Seed demo:** 1 establecimiento (Liceo Demo) y 1 año escolar (2026, ACTIVO), 7 roles base y **un usuario de prueba por rol** asignado al establecimiento: `admin@pme.cl` (Super Admin), `sostenedor@pme.cl`, `director@pme.cl`, `utp@pme.cl`, `docente@pme.cl`, `convivencia@pme.cl` y `sep@pme.cl`. Clave común: `admin123`.
- **Pruebas y CI:** pytest con cobertura ≥ 90% (actual ~98%), ruff, mypy y verificación de migraciones reversibles en un solo job de backend. Los tests usan una base temporal propia (`test_prismapme.db`) y no tocan la base de desarrollo.
- **PDF:** ReportLab ya se usa en Fase 4 para las Actas de Reunión de Planes Locales; los reportes PDF de Fase 5 reutilizarán `app/services/report_service.py`. **Tailwind CDN** queda como deuda técnica a resolver (build ligero) antes de producción.

### Re-evaluación Fase 1 — cumplimiento de la guía UI (2026-12-16)

Se re-evaluaron los hitos 1.1 a 1.5 contra `docs/sistema_de_diseno_y_reglas_ui_prisma_pme.md`. Resultado: **Fase 1 conforme**, con las siguientes correcciones aplicadas:

| Hito | Evaluación | Ajustes realizados |
| :--- | :--- | :--- |
| 1.1 Inicialización FastAPI + Jinja2 | ✅ Cumple | Tipografía Inter / Plus Jakarta Sans, Tailwind configurado, shell SaaS con sidebar `w-64` fijo `bg-[#0F172A]`, header `h-16`, contenedor `bg-[#F8FAFC]` y drawer móvil. |
| 1.2 Contexto institucional | ✅ Cumple | Tarjeta de contexto institucional en sidebar (`bg-[#1E293B] border-slate-700/50`), selector de establecimiento en header con cambio de contexto y badges de año/estado. |
| 1.3 RBAC dinámico 0/1/2 | ✅ Cumple | Navegación con item activo `bg-[#2563EB]` y estados inactivos `text-slate-400`; íconos Lucide `w-4 h-4`; matriz con tabla `overflow-x-auto`. |
| 1.4 Login y seguridad | ✅ Cumple | Login de dos columnas reestilizado a la paleta estricta (`#F8FAFC`, `#2563EB`, slate), íconos Lucide, tipografía Inter, aviso de sesión expirada; sesión con timeout de 30 min. |
| 1.5 Panel Super Admin | ✅ Cumple | Dashboard con grid KPI `grid-cols-1 sm:grid-cols-2 xl:grid-cols-4`, tarjetas `rounded-xl border-slate-200 p-5 md:p-6 shadow-xs`, formularios con inputs `h-9 rounded-lg`, tablas envueltas en `overflow-x-auto`, badges semánticos. |

**Adaptación Jinja2 de la guía:** la guía está escrita para React (`lucide-react`, `className`). En este monolito server-side se cumple con componentes Jinja2 equivalentes: macro `icon` con trazos oficiales de Lucide (tamaños `w-4 h-4` y `w-5 h-5`), macro `info` para tooltips y macro `brand_logo` con la imagen transparente `docs/imgs/icon.png`. No se usan estilos en línea.

### Bitácora de avance

- **2026-12-16 — Fase 4 completada (hitos 4.1, 4.2 y 4.3):** se crearon las tablas `instrumentos_evaluacion`, `taller_resultados`, `reunion_asistentes`, `escala_tramos_logro`, `dia_evaluaciones` y `dia_resultados_estudiante`, además de la columna `planes_locales.vinculo_plan_estrategico` (migración `339202a05316`). Se montaron los módulos `/talleres` (`TALLERES_EVAL`), `/planes-locales` (`PLANES_LOCALES`) y `/dia` (`DIA_HITOS`) con RBAC 1/2, CSRF, auditoría y aislamiento por establecimiento/año. Talleres: creación vinculada a acción PME, instrumentos con validación UTP, resultados/asistencia/habilidades y export CSV. Planes Locales: creación con vínculo a acción PME y Plan Estratégico, reuniones validadas en miércoles (`PRISMAPME_REUNIONES_SOLO_MIERCOLES=true`), asistentes internos/externos con firma y acta HTML/PDF numerada con ReportLab. DIA: 3 hitos con fechas y estándares PME, evaluaciones por curso/área/asignatura/estándar, resultados manuales e importación masiva CSV/XLSX con validación transaccional, escala de tramos configurable (defaults 1.0–3.9 Insuficiente, 4.0–4.7 Logrado, 4.8–5.4 Suficiente, 5.5–7.0 Cumplidor). Se retiraron los formularios/endpoints provisorios de `/evaluar/despliegue`, los badges «Provisorio» de la sidebar y la vista del Paso 2 quedó con resúmenes de solo lectura y enlaces a los nuevos módulos. Se agregó `reportlab>=4.0` a dependencias y pruebas de flujo, validaciones, solo lectura, CSRF e importación (cobertura total 93%).
- **2026-12-29 — Mejora de usabilidad en /evaluar:** el Paso 2 (`/evaluar/despliegue`) pasó de listar todos los estándares seleccionados apilados a un stepper que muestra un estándar a la vez con navegación Anterior/Siguiente y respeto del ancla `#estandar-{id}`. Los estándares PME ahora se sincronizan dinámicamente con las subdimensiones tocadas en los hitos DIA: al abrir Paso 1 o Paso 2 se auto-agregan (upsert, commit) los `PmeEstandarSeleccionado` de todos los estándares cuya subdimensión coincida con la de un estándar vinculado a un hito DIA o referenciado en una evaluación DIA, sin borrar los existentes ni sus acciones/meta. Se bloquea el desmarcado de estándares vinculados a hitos DIA. Se agregaron pruebas de sincronización y bloqueo. Cobertura total 93.4%.
- **2026-12-29 — Público objetivo en talleres:** el formulario de creación pregunta primero «¿Dirigido a estudiantes?»; con «Sí» muestra el curso (obligatorio, validado en servidor) y con «No» pregunta «¿Es para docentes?» (Sí → `DOCENTES`, No → `OTROS`, sin curso). Nueva columna `talleres_salidas.publico_objetivo` (migración `a6baec81ae77`, con backfill a `ESTUDIANTES` para talleres legados con curso). La etiqueta «Docente a cargo» pasa a «Profesional a cargo» en formulario, listado y detalle, que ahora muestran el público objetivo.
- **2026-12-29 — Select de curso condicionado por ciclo en DIA:** en «Nueva evaluación DIA» el curso se selecciona en dos pasos: primero el ciclo (Primer ciclo básico 1°-4°, Segundo ciclo básico 5°-8°, Primer ciclo enseñanza media 1°-2°, Segundo ciclo enseñanza media 3°-4°, según el nivel del curso) y luego el curso correspondiente; el segundo select se filtra en cliente por `data-nivel`. La clasificación se hace en `_ciclo_de_curso` y la lista se entrega agrupada (`cursos_por_ciclo`) desde `_render_dia`.
- **2026-12-29 — Select de curso condicionado por ciclo en DIA:** en «Nueva evaluación DIA» el curso ahora se selecciona en dos pasos: primero el ciclo/nivel (agrupación de cursos por `nivel`) y luego el curso correspondiente; el segundo select se filtra en cliente por `data-nivel`. La lista de cursos se ordena por nivel/letra/código y se entrega agrupada (`cursos_por_ciclo`) desde `_render_dia`.
- **2026-12-29 — Presupuesto limitado por el monto de la acción PME:** al crear o editar el presupuesto de un taller/salida, el monto no puede superar lo disponible en la acción PME (monto estimado menos lo ya asignado a otros talleres de esa misma acción). Validación en servidor tanto al crear (`POST /talleres`) como al editar (`POST /talleres/{id}/presupuesto`), con mensaje indicando el disponible; probado con acción de $300.000 y dos talleres de $100.000 + $200.000.
- **2026-12-29 — Presupuesto en talleres, gastos y monto total en el Inicio:** nuevo permiso transversal `PRESUPUESTO` («Presupuesto y Gastos», visible en la matriz de roles pero sin ítem en la sidebar; niveles por defecto: Director y Coordinador SEP 2, Sostenedor y UTP 1, resto 0). El formulario de creación de taller/salida incluye «Presupuesto destinado» (`talleres_salidas.presupuesto_asignado`, solo visible con nivel ≥1 y guardado con nivel 2). El detalle del taller muestra la sección «Presupuesto y gastos» con asignado/total gastado/saldo y permite agregar/eliminar gastos (`talleres_gastos`: concepto, monto, fecha) con nivel 2. El Inicio muestra la tarjeta «Presupuesto: monto total asignado» (monto manual por establecimiento/año en `presupuestos_asignados`, editable con nivel 2, solo lectura con nivel 1, oculta con nivel 0), con totales de asignado a talleres y gastado del contexto. Migración `308eb0a4d6af` (columnas, tablas, módulo y permisos por rol/establecimiento existentes). Cobertura total 92.0%.
- **2026-12-29 — Decisión Sí/No de talleres por acción PME:** el recuadro «Talleres / Salidas Pedagógicas» de cada acción en `/evaluar/despliegue` ahora pregunta «¿Requiere talleres o salidas pedagógicas?» con botones Sí/No persistidos en la nueva columna nullable `pme_acciones.tiene_talleres_salidas` (migración `7a2ff6da30c4`; `None`=sin definir, `True`=sí, `False`=no aplica). Con «No» se muestra «No aplica» (p. ej., acción de funcionarios con plan local/reuniones) y se oculta el enlace a Talleres; con «Sí» (o si ya hay talleres vinculados) se mantiene la lista y el enlace. Incluye endpoint `POST /evaluar/acciones/{id}/talleres-requiere` (CSRF, RBAC y auditoría) y el mismo campo como select en los formularios de crear/editar acción.
- **2026-12-29 — Borradores en formularios de /evaluar/despliegue:** la meta y las acciones PME son formularios separados; al guardar uno la página recarga y se perdía lo tipeado en el otro. Se agregó `app/static/js/form-drafts.js`: cada formulario con `data-draft-key` (meta, nueva acción y edición por estándar/acción) guarda su borrador en `localStorage` al escribir, lo restaura tras la recarga (abriendo el `<details>` si aplica) y solo limpia el borrador del formulario efectivamente guardado cuando la respuesta confirma el guardado (`?guardado=1` vía `sessionStorage`); ante un error de validación el borrador se conserva.
- **2026-12-29 — DIA e Hitos paso a paso y escala de cinco estados:** se corrigió el nombre del módulo en la sidebar («DIA y Hitos» → «DIA e Hitos», seed + migración `0484bbd13df5`). La vista `/dia` ahora es un flujo en dos pasos: Paso 1 designa las fechas de cada hito (formulario por hito con `modo=fechas`, sin tocar vínculos) y Paso 2 selecciona las subdimensiones medidas por cada hito (`modo=estandares`; al guardar se vinculan todos los estándares seleccionados de esas subdimensiones). Se mantiene compatibilidad con el POST legado (fechas + `estandares`). La escala de tramos DIA usa ahora los estados Insuficiente (1.0–3.9), Parcialmente logrado (4.0–4.7), Suficiente (4.8–5.4), Logrado (5.5–7.0) y No realizado (sin rango, 0.0–0.0, excluido de la clasificación numérica); el nombre es un select y la migración renombra la escala y las clasificaciones históricas. Cobertura total 92.9%.
- **2026-12-16 — Marcado provisorio de Hitos DIA, Talleres y Planes Locales:** se señaló en la vista `/evaluar/despliegue` (banner y badges «Provisorio · Fase 4»), en la sidebar (pill «Provisorio» para `/dia`, `/planes-locales` y `/talleres`), en `app/routers/evaluar.py`, en `AGENTS.md` y en la nota de Fase 4 de este plan que esos formularios son soporte provisorio de la Fase 3 mientras se desarrollan los módulos operativos definitivos. Al completar la Fase 4 deben trasladarse/enlazarse a sus routers y retirarse los marcadores.
- **2026-12-16 — Paso 1 Evaluar con pestañas por dimensión:** la selección de estándares ahora muestra las 4 dimensiones como tarjetas/pestañas coloreadas (azul Liderazgo, fucsia Gestión pedagógica, amarillo Formación y convivencia, verde Gestión de recursos) con sus subdimensiones; al hacer clic se muestra solo la dimensión activa con sus estándares agrupados por subdimensión y contadores de seleccionados sincronizados en vivo.
- **2026-12-16 — Raíz `/` redirige al login sin sesión:** `GET /` ahora limpia/verifica la sesión y redirige con 303 a `/login` cuando no hay usuario autenticado o está inactivo; con sesión activa (incluido Super Admin sin contexto) sigue mostrando el panel.
- **2026-12-16 — Fase 3 completada (hitos 3.1, 3.2 y 3.3):** se crearon `catalogo_estandares` con los 58 Estándares Indicativos (Decreto N° 27/2020, 4 dimensiones, 12 subdimensiones y página del PDF), `catalogo_buenas_practicas` con 8 prácticas base y cargador CSV, y las tablas de planificación PME (`pme_estandares_seleccionados`, `pme_acciones`, `pme_accion_buena_practica`, y soporte inicial para vínculos a `talleres_salidas`, `planes_locales`, `reuniones_plan_local`, `dia_hitos` y `pme_estandar_dia_hito`) en la migración `1289505d17ea`. Se implementó el wizard `/evaluar`: Paso 1 (`/evaluar/seleccion`) con selector de año del ciclo PME y los 58 estándares agrupados por dimensión/subdimensión; Paso 2 (`/evaluar/despliegue`) con meta/niveles por estándar, vinculación de hitos DIA, creación/edición de Acciones PME con responsable, fechas, financiamiento SEP, monto, estado y Buenas Prácticas, además de formularios para agregar talleres/salidas, planes locales y reuniones vinculados. Todo respeta RBAC (`EVALUAR_PME` nivel 1 lectura / 2 escritura, año cerrado degrada a lectura), CSRF y auditoría.
- **2026-12-16 — Fix filtros con valores vacíos (Nómina y Usuarios):** los formularios GET envían `curso_id=`, `establecimiento_id=`, `page=` vacíos al no seleccionar filtros; FastAPI intentaba convertirlos a `int` y devolvía 422. Ahora `curso_id` (Nómina) y `establecimiento_id`/`page` (Usuarios) se reciben como texto opcional y se parsean de forma segura, ignorando valores vacíos o inválidos.
- **2026-12-16 — Importador Appoderado acepta fechas de Excel:** `_parse_fecha` prueba primero formato chileno (`dd/mm/yyyy`) y luego formatos mes/día (`m/d/yyyy`, `m-d-yyyy`, `m/d/yy`) que Excel genera al guardar el CSV; se agregó prueba con `3/15/2016` y `5/20/2016` y curso 4C.
- **2026-12-16 — Usuarios: establecimiento, filtros dinámicos y paginador:** el listado `/admin/usuarios` ahora muestra la columna **Establecimiento al que pertenece** (con el rol asignado), incorpora búsqueda dinámica por nombre/correo mientras se escribe (fetch + reemplazo parcial sin perder el foco), filtro por establecimiento y paginación server-side de 10 usuarios por página con enlaces que conservan los filtros.
- **2026-12-16 — Fase 2 completada (hitos 2.1, 2.2 y 2.3):** se crearon los modelos `Curso`, `Estudiante`, `Matricula`, `Apoderado`, `EstudianteApoderado` y `LogImportacionAppoderado` (migración `ba8dcd5b4c55`); el servicio `app/services/appoderado_import.py` lee CSV (coma/punto y coma/tabulación) y XLSX (`openpyxl`), valida RUN con dígito verificador, columnas obligatorias, fechas, booleanos y duplicados, y hace upsert idempotente por establecimiento/año; las vistas `/nomina` (filtros por curso, nivel, estudiante, apoderado y SEP) y `/nomina/importar` (solo nivel 2 y año no cerrado) incluyen descarga de plantilla CSV, resumen de importación e historial; todo evento de importación queda en auditoría. Se probó con plantilla demo en la BD local. Además el login permite que un usuario con rol Super Admin ingrese sin establecimiento ni año lectivo, accediendo al módulo `ADMIN_RBAC` sin contexto; los demás roles siguen obligados a seleccionar ambos.
- **2026-12-16 — Matriz de permisos por establecimiento:** `rol_modulo_permisos` ahora incluye `establecimiento_id` con unicidad `(rol_id, establecimiento_id, modulo_id)` (migración `d5ee70abe2e6`, copia datos existentes a cada establecimiento). La vista `/admin/roles/{id}/matriz` permite elegir el establecimiento y guardar niveles 0/1/2 independientes por establecimiento; `nivel_permiso`, la sidebar, el dashboard y `audit_service` filtran por el establecimiento del contexto. Los seeds base crean/actualizan la matriz por cada establecimiento existente y la creación de roles inicializa sus permisos en todos los establecimientos.
- **2026-12-16 — Logs de acceso para Super Admin:** se creó la tabla `auditoria_eventos` (migración `ea3a3ae81d70`) y el servicio `audit_service` para registrar usuario, establecimiento, módulo, nivel de permiso, fecha/hora, acción y descripción. Se registran inicios de sesión y acciones de administración (crear/editar establecimiento, año escolar, rol, matriz de permisos y usuario), además de cada descarga del reporte. Bajo **Accesos y Roles** se agregó el apartado `/admin/logs` con la tabla según el boceto `docs/imgs/00boseto_tabla_de_logs.png` y el botón **Descargar reporte** (CSV UTF-8 con BOM), accesible solo con permiso de lectura del módulo `ADMIN_RBAC`.
- **2026-12-16 — RUT Base y navegación "Volver":** se agregó el campo `rut_base` a establecimientos (modelo, migración `ff9043944f7e`, formulario de alta/edición, listado, seed demo) y el componente reutilizable `back_button` con ícono de flecha Lucide ("Volver") en la parte superior izquierda de todas las vistas de administración (panel, establecimientos, años escolares, roles, matriz de permisos y usuarios), listo para reutilizar en los módulos de próximas fases.
- **2026-12-16 — Alineación visual con `docs/imgs/banana.png`:** se ajustó el shell (tarjeta de contexto con ícono de escuela, enlace Inicio en la barra lateral, perfil de usuario al pie, selector de establecimiento con chevron, pill "Año Lectivo", íconos de notificaciones/ayuda y tarjeta de perfil con inicial) y se rediseñó el inicio como panel de gestión escolar: banner "Ciclo de Mejora Prisma PME" con 3 pasos, 4 tarjetas KPI con datos reales de Fase 1 y dos tarjetas de gráficos (barras horizontales de permisos por rol y donut de usuarios por rol) con la paleta y componentes de la guía UI.
- **2026-12-16 — Re-evaluación UI Fase 1 y guía estricta:** se creó `docs/sistema_de_diseno_y_reglas_ui_prisma_pme.md`; se rediseñó el shell SaaS (sidebar oscuro fijo + drawer móvil, top header con selector de establecimiento, badges de año/estado, buscador global y perfil), se estandarizaron tipografía, paleta, botones, inputs, cards, grids y tablas responsivas en todas las vistas de Fase 1 (dashboard, establecimientos, años escolares, roles, matriz y usuarios, además del login), y se migró la iconografía a trazos Lucide mediante la macro `icon`. Fase 1 re-evaluada como conforme a la guía UI.
- **2026-12-15 — Fase 1 completada:** estructura base `app/`, configuración y conexión SQLAlchemy/Alembic, modelos de contexto institucional (establecimientos, años escolares), motor RBAC dinámico (roles, módulos, permisos 0/1/2, asignación multi-establecimiento), sesión con Argon2id + CSRF, login contextual con selector dinámico, sidebar filtrada por permisos, panel Super Admin `/admin` (establecimientos, años, roles con matriz 0/1/2, usuarios), seeds de módulos/roles/demo y suite de pruebas. Ajustes de UI: login en dos columnas, icono de marca (`docs/imgs/icon.png`) en barra lateral y login, iconos de información en formularios, ojo para mostrar contraseña en alta de usuarios, corrección de ortografía y confirmación al guardar la matriz de permisos. La sesión caduca a los 30 minutos de inactividad (configurable con `PRISMAPME_SESSION_IDLE_TIMEOUT_MINUTES`) con redirección al login.

## 1. Visión General y Stack Tecnológico

Reestructuración completa del sistema **Prisma PME** bajo una arquitectura monolítica modular server-side, eliminando dependencias de frontend SPA y formularios de alta manual para datos maestros escolares.

* **Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic v2.
* **Base de Datos y ORM:** SQLAlchemy 2.0 (async o sync estructurado), Alembic (migraciones), SQLite (desarrollo/piloto) / PostgreSQL (producción).
* **Frontend:** Plantillas **Jinja2**, HTML5, CSS (Tailwind CSS vía CDN o build ligero) y **HTMX** (opcional para interacciones parciales sin recarga completa en filtros y pasos de evaluación).
* **Procesamiento de Archivos:** `pandas` / `openpyxl` / `csv` para ingesta de exportaciones de *Appoderado* y resultados DIA; `weasyprint` o `reportlab` para generación de Actas y Reportes PDF.
* **Seguridad y Sesiones:** Cookies firmadas (`itsdangerous` / `SessionMiddleware`) o JWT en cookie `HttpOnly`, hashing de contraseñas con `passlib[bcrypt]`.

---

## 2. Arquitectura de Carpetas del Proyecto

```text
prisma_pme/
├── alembic/                      # Migraciones de base de datos
├── app/
│   ├── main.py                   # Punto de entrada FastAPI, middlewares y montaje de estáticos
│   ├── core/
│   │   ├── config.py             # Variables de entorno y configuración general
│   │   ├── database.py           # Motor SQLAlchemy y dependencia get_db
│   │   ├── security.py           # Hashing, gestión de sesiones y CSRF
│   │   └── rbac.py               # Dependencias de contexto (Establecimiento/Año) y permisos (0/1/2)
│   ├── models/                   # Modelos ORM SQLAlchemy
│   │   ├── core_auth.py          # Establecimientos, Años, Usuarios, Roles Dinámicos, Permisos
│   │   ├── nomina.py             # Cursos, Estudiantes, Apoderados (ingesta Appoderado)
│   │   ├── catalogos.py          # 58 Estándares PME + Libro Buenas Prácticas Docentes
│   │   ├── pme.py                # Selección anual, Acciones PME, Talleres, Instrumentos
│   │   ├── dia.py                # Hitos DIA (1, 2, 3), Resultados, Habilidades y Escalas de Logro
│   │   └── planes_locales.py     # Planes Locales, Reuniones (miércoles), Asistencia, Acuerdos, Actas
│   ├── schemas/                  # Esquemas Pydantic para validación de formularios e importaciones
│   ├── services/                 # Lógica de negocio pura (desacoplada de rutas HTTP)
│   │   ├── auth_service.py
│   │   ├── appoderado_import.py  # Parser y upsert idempotente de exportaciones Appoderado
│   │   ├── pme_service.py
│   │   ├── dia_service.py        # Cálculo de tramos de logro y comparativas por hito
│   │   └── report_service.py     # Exportación CSV/Excel y PDF (Actas e Informes)
│   ├── routers/                  # Controladores FastAPI que renderizan Jinja2
│   │   ├── auth.py               # /login, /logout, cambio de contexto
│   │   ├── admin_rbac.py         # /admin/* (Exclusivo Super Admin: usuarios, roles, permisos)
│   │   ├── nomina.py             # /nomina/* (Importación Appoderado + listado/filtros)
│   │   ├── evaluar.py            # /evaluar/* (Wizard Paso 1 Estándares -> Paso 2 Acciones y Apoyos)
│   │   ├── dia.py                # /dia/* (Gestión de 3 hitos y carga de resultados)
│   │   ├── planes_locales.py     # /planes-locales/* (Reuniones miércoles, firmas, actas)
│   │   ├── talleres.py           # /talleres/* (Talleres/salidas, instrumentos, notas/habilidades)
│   │   └── reportes.py           # /reportes/* (Comparativas, evidencias y descargas)
│   ├── seeds/                    # Scripts de carga inicial
│   │   ├── seed_modulos.py       # Registro maestro de módulos del sistema
│   │   ├── seed_estandares.py    # Carga de los 58 Estándares (D.S. 27/2020)
│   │   └── seed_buenas_practicas.py # Plantilla/carga del Manual de Buenas Prácticas Docentes
│   ├── templates/                # Plantillas Jinja2
│   │   ├── base.html             # Layout principal con sidebar dinámica según permisos > 0
│   │   ├── auth/
│   │   ├── admin/
│   │   ├── nomina/
│   │   ├── evaluar/
│   │   ├── dia/
│   │   ├── planes_locales/
│   │   ├── talleres/
│   │   └── reportes/
│   └── static/                   # CSS, JS mínimo, logos e íconos
├── tests/                        # Pruebas unitarias y de integración (pytest)
└── requirements.txt
```

---

## 3. Fases de Desarrollo y Lista de Tareas Detallada

### Fase 1: Cimientos, Contexto Institucional y RBAC Dinámico
*Objetivo: Establecer la base del proyecto, el inicio de sesión contextualizado (Establecimiento + Año Lectivo) y el motor de roles personalizables con niveles `0`, `1` y `2`.*

- [x] **1.1. Inicialización del proyecto FastAPI + Jinja2:**
  - Configurar estructura de carpetas, entorno virtual, `requirements.txt` y conexión a base de datos con SQLAlchemy 2.0 y Alembic.
  - Crear plantilla `base.html` con barra lateral dinámica que renderice únicamente los módulos donde el usuario tenga nivel `>= 1`.
- [x] **1.2. Modelado de Contexto Institucional:**
  - Crear tabla `establecimientos` (RBD, nombre, sostenedor, estado).
  - Crear tabla `anios_escolares` vinculada a establecimiento (`anio`, `estado`: `PLANIFICACION`, `ACTIVO`, `CERRADO`, `duracion_ciclo_pme`).
  - Implementar regla global: si `anio_escolar.estado == 'CERRADO'`, degradar automáticamente cualquier permiso `2` (escritura) a `1` (solo lectura) en toda la sesión.
- [x] **1.3. Motor de Roles Dinámicos y Permisos (`0 / 1 / 2`):**
  - Crear tabla `modulos_sistema` (código único, nombre visible, ruta base, orden en menú).
  - Crear tabla `roles` (nombre, descripción, `es_super_admin` booleano, `es_predefinido` booleano) permitiendo crear nuevos roles personalizados.
  - Crear tabla `rol_modulo_permisos` (`rol_id`, `modulo_id`, `nivel`: `0`, `1` o `2`).
  - Crear tabla `usuario_establecimiento_rol` (`usuario_id`, `establecimiento_id`, `rol_id`) para permitir que una persona tenga roles distintos si trabaja en más de un colegio.
- [x] **1.4. Flujo de Login y Dependencias de Seguridad:**
  - Desarrollar `/login` con carga dinámica de establecimientos y años escolares disponibles.
  - Implementar dependencia FastAPI `require_module_permission(modulo_codigo, min_level=1)` que valide sesión activa, contexto vigente y bloquee con HTTP `403` si el nivel es `0` (o si intenta escribir con nivel `1`).
- [x] **1.5. Panel Exclusivo de Super Admin (`/admin`):**
  - Aislar al `Super Admin` para que su menú muestre únicamente gestión de establecimientos, años escolares, usuarios, creación/edición de roles y matriz de asignación de niveles `0 / 1 / 2` por módulo.
  - Crear script `seed_modulos.py` y roles base sugeridos (Sostenedor, Director, UTP, Docente, Convivencia/Psicosocial) listos para editar o clonar.

---

### Fase 2: Módulo de Nómina e Ingesta Automática desde *Appoderado*
*Objetivo: Eliminar el alta manual de cursos, estudiantes y apoderados, centralizando la carga desde archivos exportados de Appoderado.*

- [x] **2.1. Modelado de Nómina Escolar:**
  - Crear tabla `cursos` (`establecimiento_id`, `anio_escolar_id`, `codigo_curso`, `nivel`, `letra`, `profesor_jefe_id`).
  - Crear tabla `estudiantes` (`run` normalizado sin puntos y con guion, `nombres`, `apellidos`, `fecha_nacimiento`, `estado_matricula`).
  - Crear tabla `matriculas` (`estudiante_id`, `curso_id`, `anio_escolar_id`, `numero_lista`, `es_prioritario_sep`, `es_preferente_sep`).
  - Crear tabla `apoderados` (`run`, `nombres`, `apellidos`, `telefono`, `email`) y tabla puente `estudiante_apoderado` (`estudiante_id`, `apoderado_id`, `parentesco`, `es_titular`).
  - Crear tabla `logs_importacion_appoderado` (fecha, usuario, archivo, registros nuevos, actualizados, errores).
- [x] **2.2. Servicio de Parseo y Sincronización (`appoderado_import.py`):**
  - Implementar lectura de archivos CSV/XLSX exportados desde *Appoderado*.
  - Validar formato de RUN (dígito verificador), columnas obligatorias y detectar duplicados.
  - Ejecutar operación *upsert* idempotente: crear o actualizar cursos, estudiantes, matrículas y apoderados del año activo sin duplicar registros al resubir una actualización.
- [x] **2.3. Vistas Jinja2 de Nómina (`/nomina`):**
  - Vista principal de listado y búsqueda avanzada (filtros por curso, nivel, RUN/nombre de estudiante, RUN/nombre de apoderado, condición SEP).
  - Vista de carga de archivo *Appoderado* (visible solo si `nivel == 2` y año no cerrado) con previsualización de resumen de carga e historial de importaciones.
  - Asegurar que no existan rutas ni formularios para crear cursos, alumnos o apoderados manualmente.

---

### Fase 3: Catálogos Base y Flujo Guiado "Evaluar" (PME + Pilares)
*Objetivo: Implementar el corazón pedagógico del sistema: selección anual de estándares del catálogo y despliegue operativo de acciones PME vinculadas a Planes Locales, Buenas Prácticas y DIA.*

- [x] **3.1. Catálogos Maestros:**
  - Crear tabla `catalogo_estandares` con los **58 Estándares Indicativos de Desempeño** (código `1.1` a `12.3`, dimensión, subdimensión, descripción, página PDF, rúbrica de niveles).
  - Crear tabla `catalogo_buenas_practicas` (código, capítulo/dimensión, título, descripción pedagógica, indicadores de observación) preparada para recibir el segundo libro vía seed/CSV.
  - Crear scripts `seed_estandares.py` y `seed_buenas_practicas.py`.
- [x] **3.2. Modelado de Planificación Anual PME:**
  - Crear tabla `pme_estandares_seleccionados` (`establecimiento_id`, `anio_escolar_id`, `anio_ciclo_pme`, `estandar_id`, `meta_anual`, `nivel_logro_inicial`, `nivel_logro_final`).
  - Crear tabla `pme_acciones` (`estandar_seleccionado_id`, `nombre`, `descripcion`, `responsable_id`, `fecha_inicio`, `fecha_termino`, `financiamiento_sep`, `monto_estimado`, `estado`).
  - Crear tabla puente `pme_accion_buena_practica` para asociar estrategias del libro de Buenas Prácticas Docentes a cada acción PME.
- [x] **3.3. Flujo Guiado `/evaluar` (Wizard en 2 Pasos):**
  - **Paso 1 (`/evaluar/seleccion`):** Selector de año del ciclo PME + tabla agrupada por las 4 dimensiones y 12 subdimensiones con checkboxes para marcar los estándares a trabajar/evaluar. Botón **"Siguiente"**.
  - **Paso 2 (`/evaluar/despliegue`):** Muestra exclusivamente los estándares seleccionados en el Paso 1. Por cada estándar permite crear/editar **Acciones PME** y enlazar directamente:
    1. **Buenas Prácticas Docentes** aplicables.
    2. **Talleres o Salidas Pedagógicas** asociados.
    3. **Planes Locales y Reuniones** vinculados.
    4. **Indicadores / Hitos DIA** que miden el avance del estándar.

---

### Fase 4: Pilares de Apoyo (Talleres, Instrumentos, Planes Locales y DIA)
*Objetivo: Construir los módulos operativos que ejecutan y miden el cumplimiento de las acciones PME.*

- [x] **4.1. Talleres, Salidas Pedagógicas e Instrumentos (`/talleres`):**
  - Crear tablas `talleres_salidas` (vinculada a `pme_accion_id`, tipo: `TALLER` o `SALIDA_PEDAGOGICA`, curso objetivo, docente a cargo, fechas).
  - Crear tabla `instrumentos_evaluacion` (nombre, tipo: rúbrica/pauta/lista de cotejo, habilidades evaluadas, estado validación UTP: `BORRADOR`, `VALIDADO`, `OBSERVADO`).
  - Crear tabla `taller_resultados` (`taller_id`, `instrumento_id`, `estudiante_id`, `nota`, `nivel_logro`, `habilidades_json`, `asistencia`).
- [x] **4.2. Planes Locales, Reuniones (Miércoles) y Actas (`/planes-locales`):**
  - Crear tabla `planes_locales` (vinculado a establecimiento/año y opcionalmente a acciones PME o Plan Estratégico).
  - Crear tabla `reuniones_plan_local` (`plan_local_id`, `fecha`, `hora_inicio`, `hora_termino`, `lugar`, `temario`, `acuerdos`).
  - Implementar validación configurable en servicio: **restringir agendamiento inicial a días miércoles** (con parámetro en configuración del establecimiento por si se flexibiliza a futuro).
  - Crear tabla `reunion_asistentes` (`reunion_id`, `usuario_id` o externo, `cargo`, `firmo_asistencia`, `fecha_firma`).
  - Crear módulo de generación de **Acta de Reunión** (numerada, con asistentes firmantes, acuerdos y vínculo al Plan Estratégico) exportable a PDF.
- [x] **4.3. Módulo DIA por Hitos y Escala de Clasificación (`/dia`):**
  - Crear tabla `dia_hitos` (`establecimiento_id`, `anio_escolar_id`, `numero_hito`: `1` Diagnóstico, `2` Monitoreo Intermedio, `3` Evaluación de Cierre, `fecha_inicio`, `fecha_cierre`).
  - Crear tabla `dia_evaluaciones` (`hito_id`, `curso_id`, `area`: `ACADEMICA` o `SOCIOEMOCIONAL`, `asignatura_o_dimension`, `estandar_id` opcional).
  - Crear tabla `dia_resultados_estudiante` (`evaluacion_id`, `estudiante_id`, `puntaje_o_nota`, `porcentaje_logro`, `tramo_clasificacion`, `habilidades_detalle_json`).
  - Crear tabla configurable `escala_tramos_logro` por establecimiento/año para clasificar notas/resultados (corrigiendo traslapes de frontera, por ejemplo: `1.0–3.9` Insuficiente, `4.0–4.7` Logrado, `4.8–5.4` Suficiente, `5.5–7.0` Cumplidor, editable por UTP/Directivo).
  - Implementar importador masivo (CSV/XLSX) y registro por curso/hito de resultados y habilidades DIA.

---

### Fase 5: Reportes, Comparativas, Trazabilidad y Cierre
*Objetivo: Consolidar la evidencia para toma de decisiones, rendición SEP y auditoría.*

- [ ] **5.1. Motor de Comparativas (`/reportes/comparativas`):**
  - **Evolución Longitudinal:** Estudiante vs. sí mismo entre Hito 1, Hito 2 y Hito 3.
  - **Comparativa Intra-Nivel:** Curso vs. Curso paralelo (ej. `4°A` vs. `4°B`) por área académica y socioemocional.
  - **Impacto PME:** Cruce entre participación en talleres/buenas prácticas y variación de tramo de logro en el estándar asociado.
- [ ] **5.2. Exportación de Evidencias y Bitácora de Auditoría:**
  - Implementar exportación en CSV/XLSX y PDF para reportes de Estándares PME, Resultados DIA, Asistencia a Talleres y Actas de Planes Locales (disponible para niveles `1` y `2`).
  - Registrar en tabla `auditoria_eventos` todas las cargas de *Appoderado*, cambios de permisos, validaciones de instrumentos, firmas de actas y descargas de reportes.
- [ ] **5.3. Pruebas y Puesta en Marcha:**
  - Escribir suite `pytest` verificando aislamiento de datos por establecimiento/año, bloqueo total de escritura en año `CERRADO`, aislamiento del `Super Admin` y cumplimiento estricto de niveles `0 / 1 / 2`.