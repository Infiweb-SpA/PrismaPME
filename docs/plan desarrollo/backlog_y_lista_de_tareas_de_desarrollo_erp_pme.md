# Plan de Desarrollo y Lista de Tareas — ERP Gestión PME Escolar

Este documento define el stack, la arquitectura, las entidades base y el alcance funcional ordenado por fases. El **cómo y en qué orden** se construye está en `plan_de_ejecucion_y_hitos.md` (slices, Definition of Done, dependencias y ADRs).

**Regla de trabajo:** este backlog define *qué*; el plan de ejecución define *cómo*. Nada se programa sin un slice con criterio de aceptación en el plan de ejecución.

## Stack y Arquitectura Definidos
- **Backend:** **FastAPI** siguiendo **Clean Architecture** (`domain/`, `application/`, `infrastructure/`, `interfaces/api/`).
- **Base de Datos:** **SQLite** (modo `WAL`, claves foráneas activas y respaldos automatizados) como base principal para operación *on-premise* y despliegues simples en nube, abstraída mediante repositorios/SQLAlchemy para escalar sin fricción.
- **Frontend:** **React** (organizado por módulos de dominio y componentes compartidos) con **gráficas comparativas interactivas** (Estudiante vs. Sí Mismo, Curso A vs. B, y comparativas entre niveles como 5° vs. 8°).
- **Modos de Despliegue:** Configuración unificada por entorno para correr como **servicio local on-premise** en un equipo del establecimiento o **desplegado en nube** (VPS / contenedor).

## Modelo de Datos Core (Entidades Principales)
1. **Núcleo, Seguridad y Despliegue:** `establecimientos`, `anio_escolar`, `usuarios`, `roles`, `permisos`, `usuario_rol_establecimiento`, `tokens_acceso_publico`, `audit_logs`, `respaldos_sistema`.
2. **Marco PME y Planes Locales:** `dimensiones`, `subdimensiones`, `estandares_indicativos` (58 estándares), `pme_anual`, `pme_estandares_seleccionados`, `pme_acciones`, `manual_buenas_practicas`, `planes_locales`, `reuniones_gestion`, `reunion_asistentes_firmas`, `reunion_acuerdos`.
3. **Académico, DIA y Appoderado:** `cursos`, `estudiantes`, `apoderados`, `estudiante_apoderado`, `hitos_dia` (`INICIAL`, `INTERMEDIO`, `FINAL`), `ingestas_appoderado`, `registros_academicos`, `resultados_dia`.
4. **Talleres, Salidas y Validación UTP:** `talleres_salidas`, `instrumentos_evaluacion` (`CHECKLIST` | `RUBRICA`, estado UTP), `evaluaciones_habilidades`, `asistencia_talleres_salidas`.
5. **Alertas, Psicosocial, Convivencia y Entrevistas:** `reglas_alerta`, `alertas_generadas`, `derivaciones_psicosociales`, `convivencia_registros` (`FORMATIVA_REPARADORA` | `DISCIPLINARIA`), `entrevistas_apoderados`.
6. **Evidencias:** `evidencias_documentales`.

> `anio_escolar` es transversal: toda entidad transaccional referencia el establecimiento y el año escolar activo. Ver ADR-002.

## Lista de Tareas de Desarrollo por Fases

### FASE 0: Fundaciones Técnicas
- [x] **F0.1:** Cerrar las decisiones arquitectónicas (ADR-001 a ADR-010): multi-tenancy, año escolar, identificadores, sesión, firma, presupuesto, archivos, datos sensibles, base de datos y concurrencia. → 7 aceptados; ADR-005, ADR-008 y ADR-010 pendientes de criterio de negocio.
- [x] **F0.2:** Levantar esqueleto backend **FastAPI**: app factory, configuración por entorno, logging estructurado, manejo uniforme de errores, `/health` y `/version`. → `src/prismapme/`, 10 pruebas en verde.
- [x] **F0.3:** Implementar capa de datos: **SQLAlchemy 2.0**, Alembic baseline, pragmas `journal_mode=WAL` y `foreign_keys=ON`, Unit of Work y repositorio base. → 26 pruebas, migración reversible y alcance obligatorio por establecimiento.
- [x] **F0.4:** Levantar esqueleto frontend **React + TypeScript**: router, layout, cliente API, TanStack Query y pantalla de login con datos mock. → `frontend/`, build sin advertencias y proxy a `/health` verificado.
- [x] **F0.5:** Configurar calidad y CI: Ruff, mypy, pytest, vitest, pre-commit y pipeline `lint + test + build`. → 26 pruebas backend, 12 frontend, pre-commit y CI de tres jobs.
- [ ] **F0.6:** Dejar el entorno ejecutable con `docker compose up` (API + web + seed mínimo), `.env.example` y comando único de arranque. → Escrito (`deploy/`, `compose.yaml`) pero **no verificado**: no hay Docker en la máquina de desarrollo.
- [x] **F0.7:** Implementar respaldos: script de backup/restore y prueba de restauración documentada. → `scripts/respaldar.py`, `scripts/restaurar.py`, 12 pruebas y `docs/operacion/respaldos.md`.

### FASE 1: Identidad, Alcance y Accesos Públicos
- [x] **F1.1:** Gestionar **establecimientos** y **año escolar** (estado `PLANIFICACION` / `ACTIVO` / `CERRADO`, uno activo por establecimiento, cierre en solo lectura). → API `/api/establecimientos`, pantalla en `/establecimientos`, RUT con módulo 11 y 37 pruebas nuevas.
- [x] **F1.2:** Implementar autenticación: contraseña con Argon2id, access corto, refresh rotativo revocable en base, bloqueo por intentos fallidos y logout. → `usuario` y `refresh_token` (migración 0002), `/api/auth/{login,refresh,logout,yo}`, rutas de negocio protegidas y 17 pruebas nuevas.
- [x] **F1.3:** Implementar motor **RBAC** con arquitectura multi-establecimiento: roles, permisos y asignación `usuario_rol_establecimiento`, con denegación por defecto y alcance forzado en la capa de repositorio. → 5 roles, 20 permisos, migración 0003 y 16 pruebas nuevas.
- [x] **F1.4:** Implementar `audit_logs` append-only (sin edición ni borrado) con consulta por entidad, usuario y fecha. → Migración 0004 con disparadores, `/api/auditoria` y 12 pruebas.
- [x] **F1.5:** Construir interfaz de administración mínima: login, gestión de usuarios y roles, selector de establecimiento y año activo. → Pantalla `/usuarios`, alta y desactivación, asignación de roles y selector global en la cabecera.
- [x] **F1.6:** Construir **Servicio de Accesos Públicos (Sin Rol)** con tokens temporales firmados, QR, expiración, un solo uso, revocación y límite de intentos:
  - **F1.6.1** Asistencia de alumnos en salidas pedagógicas/talleres.
  - **F1.6.2** Firma de asistencia en reuniones de planes locales.
  - **F1.6.3** Firma digital de apoderados en entrevistas (en pantalla o mediante enlace).
  → Tres tipos sobre un mismo mecanismo de enlace reutilizable; ver ADR-011. NO es de un solo uso: el enlace sirve para muchas personas hasta vencer o cerrarse.
- [x] **F1.7:** Implementar **evidencia de firma** reutilizable: hash SHA-256, timestamp UTC, IP, dispositivo, método y token utilizado. → Tabla `evidencia_firma` append-only (migración 0006), huella canónica verificable, comprobante público y vista administrativa.
- [x] **F1.8:** Construir suite de pruebas de seguridad: matriz RBAC parametrizada, token expirado/reutilizado/revocado y e2e de los 3 flujos públicos. → 5 roles contra endpoints reales, sesión endurecida (refresh vencido, tipo incorrecto, usuario desactivado, tiempo constante) y e2e de salida, reunión y entrevista.

### FASE 2: Catálogo de Estándares, Selección PME y Planes Locales
- [x] **T2.0:** Implementar la **nómina del establecimiento** con validación de RUN (módulo 11). Se ejecuta en tres slices:
  - [x] **T2.0.1:** CRUD de **cursos** por establecimiento y año, con nombre único y año cerrado de solo lectura. → Tabla `curso` (migración 0008), `academico.editar`, auditoría y pantalla `/cursos`.
  - [x] **T2.0.2:** CRUD de **estudiantes** por año y curso, con RUN válido y único dentro del año. → Tabla `estudiante` (migración 0009), módulo 11, guardia de borrado de curso y pantalla `/estudiantes`.
  - [x] **T2.0.3:** CRUD de **apoderados** y vínculo `estudiante_apoderado` con parentesco y titular. → Tablas `apoderado` y `estudiante_apoderado` (migración 0010), titular único y pantalla `/apoderados`.
- [x] **T2.1:** Cargar catálogo de los **58 Estándares Indicativos de Desempeño** (4 dimensiones, 12 subdimensiones) con trazabilidad a la fuente oficial y validación funcional. → Tablas globales (migración 0011), enunciado y página del PDF por estándar, API `/api/catalogo/estandares` y pantalla `/pme`; ADR-014. El catálogo base del **Manual de Buenas Prácticas Docentes** no está en este PDF y queda pendiente como fuente aparte.
- [x] **T2.2:** Selección anual de estándares e indicadores priorizados. → Tablas `pme_anual` y `pme_estandar_seleccionado` (migración 0012), API y selección desde `/pme`, con unicidad y año editable.
- [x] **T2.3:** Desarrollar CRUD de **Acciones PME** (metas, responsables, plazos, presupuesto y requisito de evidencia). → Tabla `pme_accion` (migración 0013), vínculo a estándar seleccionado, presupuesto CLP entero, auditoría y pantalla `/acciones`.
- [x] **T2.4:** Desarrollar **Planes Locales y Reuniones de Gestión** con registro de decisiones/acuerdos y firma de asistencia vía QR (reutiliza F1.6.2 y F1.7). → Tablas `plan_local`, `reunion_gestion` y `acuerdo_reunion` (migración 0014), enlace de asistencia tipo `REUNION`, auditoría y pantalla `/planes`.

### FASE 3: Talleres, Salidas Pedagógicas, Checklists/Rúbricas y Validación UTP
- [x] **T3.1:** Crear gestión de **Talleres y Salidas Pedagógicas** vinculados a Acciones PME. → Tabla `taller` (migración 0015), `TALLER`/`SALIDA`, filtros, auditoría y pantalla `/talleres`.
- [x] **T3.2:** Desarrollar constructor de **Listas de Cotejo / Checklists cuantificables y Rúbricas** para medir habilidades observables, con versionado del instrumento. → Tablas de instrumento, versión, criterios y niveles (migración 0016), definición por `PUT`, copia al crear versión, inmutabilidad fuera de `BORRADOR` y pantalla `/instrumentos`.
- [x] **T3.3:** Implementar **Flujo de Validación UTP** (`BORRADOR` → `EN_REVISION` → `OBSERVADO` / `VALIDADO`) con trazabilidad de quién valida. → Transiciones en dominio, columnas de envío/revisión y observaciones (migración 0017), endpoints con `talleres.editar`/`talleres.validar` y panel de revisión en `/instrumentos`.
- [x] **T3.4:** Crear interfaz de registro de asistencia (incluyendo check-in QR) y evaluación por habilidades con cálculo automático de `% de logro`. → Enlace de asistencia por taller (reutiliza F1.6/F1.7), evaluaciones con versión validada, cálculo de logro en dominio, API y pantalla `/evaluaciones`.

### FASE 4: Ingesta Appoderado (CSV/XLSX), 3 Hitos DIA y Gráficas Comparativas
- [x] **T4.1:** Construir **Importador CSV/XLSX de *Appoderado*** con mapeo flexible de columnas, plantillas reutilizables y previsualización/validación previa a guardar. → Lector CSV/XLSX, plantillas por establecimiento, previsualización con errores por fila, confirmación todo o nada, API y pantalla `/importaciones`.
- [x] **T4.2:** Implementar gestión de los **3 Hitos Anuales DIA** (*Inicial*, *Intermedio*, *Final*) por estudiante y por curso. → Resultado único por estudiante, hito y año con puntaje global y/o por indicador; resumen por curso; año cerrado en solo lectura; API y pantalla `/dia`.
- [x] **T4.3:** Implementar las **agregaciones comparativas** (la lógica de negocio, sin interfaz): → Dominio y casos de uso de estudiante vs. sí mismo, curso vs. curso y nivel vs. nivel, con API de solo lectura `GET /comparativas/...` y 8 pruebas.
  - **Estudiante vs. Sí Mismo** (evolución longitudinal entre hitos/períodos).
  - **Curso vs. Curso** (ej. 8°A vs. 8°B).
  - **Nivel / Ciclo vs. Nivel / Ciclo** (ej. 5° Básico vs. 8° Básico).
- [x] **T4.4:** Desarrollar en **React** el **Motor de Gráficas Comparativas**: visualización interactiva de las tres comparativas, con filtros y exportación. → Pantalla `/comparativas` con gráficas SVG, filtros por año/curso/hito/métrica/indicador y exportación CSV por comparativa.

### FASE 5: Motor de Alertas, Derivación Psicosocial, Convivencia Formativa y Entrevistas
- [x] **T5.0:** Implementar **configuración de reglas de alerta** (umbral, tipo, destinatario y activación por año). → CRUD por establecimiento y año con tipo, operador, umbral 0..100, destinatario por rol y activa; permisos `alertas.*`; API y pantalla `/alertas`.
- [x] **T5.1:** Implementar **Motor de Reglas y Alertas Automáticas** sobre cargas de *Appoderado*, hitos DIA, habilidades y convivencia, vinculando sugerencias del *Manual de Buenas Prácticas Docentes*. → Evaluación de reglas activas con deduplicación por regla/estudiante/período, estados, filtros, sugerencias genéricas (Manual pendiente de fuente) y pantalla `/alertas`.
- [x] **T5.2:** Implementar **Derivación y Seguimiento Psicosocial** con acceso restringido por campo y auditoría de lectura. → Tablas separadas, textos clínicos cifrados en reposo, permisos `psicosocial.*`, transiciones de estado, lectura auditada y pantalla `/psicosocial`; retención/consentimiento de ADR-008 siguen pendientes de negocio/legal.
- [ ] **T5.3:** Implementar **Convivencia Formativa y Medidas Reparadoras** (ej. actividades formativas/charlas supervisadas hacia cursos menores) y su seguimiento.
- [ ] **T5.4:** Implementar **Libro Digital de Entrevistas con Apoderados** con compromisos, fechas de seguimiento y firma digital presencial o por enlace (reutiliza F1.6.3 y F1.7).

### FASE 6: Repositorio de Evidencias, Dashboards y Expediente de Cumplimiento
- [ ] **T6.1:** Construir **Repositorio Central de Evidencias** (actas firmadas, firmas QR, instrumentos validados, respaldos y hash de integridad) con almacenamiento abstraído (local/S3).
- [ ] **T6.2:** Desarrollar **Dashboards por Rol** en React con indicadores PME, estado de alertas y comparativas clave.
- [ ] **T6.3:** Construir **Generador de Expediente de Cumplimiento PME**:
  - **T6.3a** Generación del expediente en PDF.
  - **T6.3b** Empaquetado ZIP con manifiesto.
  - **T6.3c** Verificación de integridad del expediente.

## Workstreams Transversales (permanentes)

No pertenecen a una fase y no se cierran. El detalle está en el plan de ejecución, §5.

- **Seguridad:** denegado por defecto, revisión de permisos en cada PR, dependencias sin vulnerabilidades críticas.
- **Testing:** todo slice con test de camino feliz y de error; un test de regresión por bug corregido.
- **Datos:** toda entidad transaccional con `establecimiento_id` y `anio_escolar_id`; migraciones reversibles.
- **DevOps:** pipeline verde obligatorio; respaldo diario; restore probado mensualmente.
- **UX:** toda pantalla con estados de carga, vacío, error y sin permiso.
- **Datos personales:** acceso por campo en información sensible, auditoría de lectura y retención definida.
