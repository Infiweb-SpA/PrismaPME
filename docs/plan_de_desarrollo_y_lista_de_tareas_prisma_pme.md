# Plan de Desarrollo y Lista de Tareas: Prisma PME (FastAPI + Jinja2)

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

- [ ] **1.1. Inicialización del proyecto FastAPI + Jinja2:**
  - Configurar estructura de carpetas, entorno virtual, `requirements.txt` y conexión a base de datos con SQLAlchemy 2.0 y Alembic.
  - Crear plantilla `base.html` con barra lateral dinámica que renderice únicamente los módulos donde el usuario tenga nivel `>= 1`.
- [ ] **1.2. Modelado de Contexto Institucional:**
  - Crear tabla `establecimientos` (RBD, nombre, sostenedor, estado).
  - Crear tabla `anios_escolares` vinculada a establecimiento (`anio`, `estado`: `PLANIFICACION`, `ACTIVO`, `CERRADO`, `duracion_ciclo_pme`).
  - Implementar regla global: si `anio_escolar.estado == 'CERRADO'`, degradar automáticamente cualquier permiso `2` (escritura) a `1` (solo lectura) en toda la sesión.
- [ ] **1.3. Motor de Roles Dinámicos y Permisos (`0 / 1 / 2`):**
  - Crear tabla `modulos_sistema` (código único, nombre visible, ruta base, orden en menú).
  - Crear tabla `roles` (nombre, descripción, `es_super_admin` booleano, `es_predefinido` booleano) permitiendo crear nuevos roles personalizados.
  - Crear tabla `rol_modulo_permisos` (`rol_id`, `modulo_id`, `nivel`: `0`, `1` o `2`).
  - Crear tabla `usuario_establecimiento_rol` (`usuario_id`, `establecimiento_id`, `rol_id`) para permitir que una persona tenga roles distintos si trabaja en más de un colegio.
- [ ] **1.4. Flujo de Login y Dependencias de Seguridad:**
  - Desarrollar `/login` con carga dinámica de establecimientos y años escolares disponibles.
  - Implementar dependencia FastAPI `require_module_permission(modulo_codigo, min_level=1)` que valide sesión activa, contexto vigente y bloquee con HTTP `403` si el nivel es `0` (o si intenta escribir con nivel `1`).
- [ ] **1.5. Panel Exclusivo de Super Admin (`/admin`):**
  - Aislar al `Super Admin` para que su menú muestre únicamente gestión de establecimientos, años escolares, usuarios, creación/edición de roles y matriz de asignación de niveles `0 / 1 / 2` por módulo.
  - Crear script `seed_modulos.py` y roles base sugeridos (Sostenedor, Director, UTP, Docente, Convivencia/Psicosocial) listos para editar o clonar.

---

### Fase 2: Módulo de Nómina e Ingesta Automática desde *Appoderado*
*Objetivo: Eliminar el alta manual de cursos, estudiantes y apoderados, centralizando la carga desde archivos exportados de Appoderado.*

- [ ] **2.1. Modelado de Nómina Escolar:**
  - Crear tabla `cursos` (`establecimiento_id`, `anio_escolar_id`, `codigo_curso`, `nivel`, `letra`, `profesor_jefe_id`).
  - Crear tabla `estudiantes` (`run` normalizado sin puntos y con guion, `nombres`, `apellidos`, `fecha_nacimiento`, `estado_matricula`).
  - Crear tabla `matriculas` (`estudiante_id`, `curso_id`, `anio_escolar_id`, `numero_lista`, `es_prioritario_sep`, `es_preferente_sep`).
  - Crear tabla `apoderados` (`run`, `nombres`, `apellidos`, `telefono`, `email`) y tabla puente `estudiante_apoderado` (`estudiante_id`, `apoderado_id`, `parentesco`, `es_titular`).
  - Crear tabla `logs_importacion_appoderado` (fecha, usuario, archivo, registros nuevos, actualizados, errores).
- [ ] **2.2. Servicio de Parseo y Sincronización (`appoderado_import.py`):**
  - Implementar lectura de archivos CSV/XLSX exportados desde *Appoderado*.
  - Validar formato de RUN (dígito verificador), columnas obligatorias y detectar duplicados.
  - Ejecutar operación *upsert* idempotente: crear o actualizar cursos, estudiantes, matrículas y apoderados del año activo sin duplicar registros al resubir una actualización.
- [ ] **2.3. Vistas Jinja2 de Nómina (`/nomina`):**
  - Vista principal de listado y búsqueda avanzada (filtros por curso, nivel, RUN/nombre de estudiante, RUN/nombre de apoderado, condición SEP).
  - Vista de carga de archivo *Appoderado* (visible solo si `nivel == 2` y año no cerrado) con previsualización de resumen de carga e historial de importaciones.
  - Asegurar que no existan rutas ni formularios para crear cursos, alumnos o apoderados manualmente.

---

### Fase 3: Catálogos Base y Flujo Guiado "Evaluar" (PME + Pilares)
*Objetivo: Implementar el corazón pedagógico del sistema: selección anual de estándares del catálogo y despliegue operativo de acciones PME vinculadas a Planes Locales, Buenas Prácticas y DIA.*

- [ ] **3.1. Catálogos Maestros:**
  - Crear tabla `catalogo_estandares` con los **58 Estándares Indicativos de Desempeño** (código `1.1` a `12.3`, dimensión, subdimensión, descripción, página PDF, rúbrica de niveles).
  - Crear tabla `catalogo_buenas_practicas` (código, capítulo/dimensión, título, descripción pedagógica, indicadores de observación) preparada para recibir el segundo libro vía seed/CSV.
  - Crear scripts `seed_estandares.py` y `seed_buenas_practicas.py`.
- [ ] **3.2. Modelado de Planificación Anual PME:**
  - Crear tabla `pme_estandares_seleccionados` (`establecimiento_id`, `anio_escolar_id`, `anio_ciclo_pme`, `estandar_id`, `meta_anual`, `nivel_logro_inicial`, `nivel_logro_final`).
  - Crear tabla `pme_acciones` (`estandar_seleccionado_id`, `nombre`, `descripcion`, `responsable_id`, `fecha_inicio`, `fecha_termino`, `financiamiento_sep`, `monto_estimado`, `estado`).
  - Crear tabla puente `pme_accion_buena_practica` para asociar estrategias del libro de Buenas Prácticas Docentes a cada acción PME.
- [ ] **3.3. Flujo Guiado `/evaluar` (Wizard en 2 Pasos):**
  - **Paso 1 (`/evaluar/seleccion`):** Selector de año del ciclo PME + tabla agrupada por las 4 dimensiones y 12 subdimensiones con checkboxes para marcar los estándares a trabajar/evaluar. Botón **"Siguiente"**.
  - **Paso 2 (`/evaluar/despliegue`):** Muestra exclusivamente los estándares seleccionados en el Paso 1. Por cada estándar permite crear/editar **Acciones PME** y enlazar directamente:
    1. **Buenas Prácticas Docentes** aplicables.
    2. **Talleres o Salidas Pedagógicas** asociados.
    3. **Planes Locales y Reuniones** vinculados.
    4. **Indicadores / Hitos DIA** que miden el avance del estándar.

---

### Fase 4: Pilares de Apoyo (Talleres, Instrumentos, Planes Locales y DIA)
*Objetivo: Construir los módulos operativos que ejecutan y miden el cumplimiento de las acciones PME.*

- [ ] **4.1. Talleres, Salidas Pedagógicas e Instrumentos (`/talleres`):**
  - Crear tablas `talleres_salidas` (vinculada a `pme_accion_id`, tipo: `TALLER` o `SALIDA_PEDAGOGICA`, curso objetivo, docente a cargo, fechas).
  - Crear tabla `instrumentos_evaluacion` (nombre, tipo: rúbrica/pauta/lista de cotejo, habilidades evaluadas, estado validación UTP: `BORRADOR`, `VALIDADO`, `OBSERVADO`).
  - Crear tabla `taller_resultados` (`taller_id`, `instrumento_id`, `estudiante_id`, `nota`, `nivel_logro`, `habilidades_json`, `asistencia`).
- [ ] **4.2. Planes Locales, Reuniones (Miércoles) y Actas (`/planes-locales`):**
  - Crear tabla `planes_locales` (vinculado a establecimiento/año y opcionalmente a acciones PME o Plan Estratégico).
  - Crear tabla `reuniones_plan_local` (`plan_local_id`, `fecha`, `hora_inicio`, `hora_termino`, `lugar`, `temario`, `acuerdos`).
  - Implementar validación configurable en servicio: **restringir agendamiento inicial a días miércoles** (con parámetro en configuración del establecimiento por si se flexibiliza a futuro).
  - Crear tabla `reunion_asistentes` (`reunion_id`, `usuario_id` o externo, `cargo`, `firmo_asistencia`, `fecha_firma`).
  - Crear módulo de generación de **Acta de Reunión** (numerada, con asistentes firmantes, acuerdos y vínculo al Plan Estratégico) exportable a PDF.
- [ ] **4.3. Módulo DIA por Hitos y Escala de Clasificación (`/dia`):**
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