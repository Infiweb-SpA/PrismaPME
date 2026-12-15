# Plan de Ejecución y Hitos — PrismaPME

> **Estado del documento:** vigente · **Versión:** 1.0 · **Última actualización:** 2026-12-09
>
> **Documentos relacionados**
> - `arquitectura_y_flujos_del_erp_escolar_pme.md` → qué es el sistema (visión, roles, flujos).
> - `backlog_y_lista_de_tareas_de_desarrollo_erp_pme.md` → alcance funcional e inventario de tareas.
> - `../diagramas/esquema.excalidraw` → mapa de capas 0-4 del dominio.
> - `../../docs/articles-207508_estandar.pdf` → fuente oficial del catálogo de estándares.

---

## 0. Cómo usar este documento

Este documento responde **cómo y en qué orden se construye**. El backlog responde **qué se construye**.

**Regla de oro:** nada se programa si no está desglosado aquí como slice con criterio de aceptación. Si aparece un requisito nuevo, primero se agrega al backlog, después se recorta aquí y recién entonces se implementa.

**Regla de cambio:** si un slice necesita más de 2 días, se parte. Si una fase se desvía más de 30% de su estimación, se detiene el avance y se replanifica antes de seguir.

**Regla de alcance:** las fases 2-6 se detallan al mismo nivel solo cuando la fase anterior está cerrada. Detallarlas antes genera trabajo que se descarta.

### Estado de las fases

| Fase | Nombre | Estado | Estimación |
|---|---|---|---|
| 0 | Fundaciones técnicas | Casi cerrada: F0.6 sin verificar | 7-9 días |
| 1 | Identidad y alcance | **Cerrada** el 2026-12-14 (F1.1-F1.8) | 13-15 días |
| 2 | Catálogo PME y planes locales | **Cerrada** el 2026-12-14 (T2.1-T2.4) | 10-12 días |
| 3 | Talleres, instrumentos y validación UTP | **Cerrada** el 2026-12-14 (T3.1-T3.4) | 12-14 días |
| 4 | Ingesta Appoderado, DIA y comparativas | **Cerrada** el 2026-12-15 (T4.1-T4.4) | 14-16 días |
| 5 | Alertas, psicosocial, convivencia y entrevistas | En curso (T5.0-T5.1 hechos, sigue T5.2) | 12-14 días |
| 6 | Evidencias, dashboards y expediente | Esbozada | 10-12 días |

Las estimaciones asumen **un desarrollador full-time** y no incluyen validación funcional con el establecimiento.

---

## 1. Convenciones de trabajo

### 1.1 Unidad de entrega: slice vertical

Cada slice atraviesa todas las capas y termina en algo demostrable:

```
migración → modelo de dominio → caso de uso → endpoint → pantalla → tests → demo
```

Prohibido entregar "el backend de tres slices" y "el frontend después". Un slice está cerrado o no está cerrado.

### 1.2 Definition of Ready (antes de empezar)

- [ ] Criterio de aceptación escrito y verificable.
- [ ] Entidades y permisos identificados.
- [ ] Decisión arquitectónica que lo afecta ya está en un ADR.
- [ ] Dependencias de slices anteriores cerradas.

### 1.3 Definition of Done (aplica a todo slice)

- [ ] Código mergeado a `main`.
- [ ] Migración Alembic reversible (`upgrade` + `downgrade` probados).
- [ ] Test de caso feliz y de caso error/borde.
- [ ] Sin hallazgos de Ruff ni mypy.
- [ ] Endpoint visible y correcto en OpenAPI.
- [ ] Pantalla con estados: cargando, vacío, error y sin permiso.
- [ ] Permisos RBAC verificados para al menos dos roles distintos.
- [ ] Demo de 2 minutos ejecutada por quien desarrolló.
- [ ] Documentación tocada actualizada (backlog, ADR o este plan).

### 1.4 Ramas y commits

- Rama: `fase0/F0-3-capa-de-datos` · `fase1/F1-2-sesion-jwt`.
- Commit: `feat(auth): refresh token rotativo con revocación`.
- Un PR por slice. Un slice no se reabre para "agregarle algo"; se crea otro slice.

### 1.5 Cierre de fase

Una fase se cierra cuando todos sus slices están en Done, la demo de la fase está aprobada y la tabla de control de avance (§9) está actualizada.

---

## 2. Fase 0 — Fundaciones técnicas

**Objetivo:** que exista un sistema ejecutable, testeado y desplegable, aunque todavía no haga nada útil de negocio.

**Sin esta fase, cada fase siguiente paga deuda de infraestructura.**

| ID | Tarea | Entregable | DoD específico | Días |
|---|---|---|---|---|
| F0.1 | Cerrar decisiones arquitectónicas | ADR-001 a ADR-010 aprobados (§7) | Cada ADR con decisión, alternativas y consecuencias | 2 |
| F0.2 | Esqueleto backend | FastAPI con app factory, settings por entorno, logging estructurado, manejo uniforme de errores, `/health` y `/version` | Arranca en local (contenedor se valida en F0.6); error 500 no filtra trazas al cliente | 1 |
| F0.3 | Capa de datos | SQLAlchemy 2.0, Alembic baseline, pragmas `journal_mode=WAL` y `foreign_keys=ON`, Unit of Work y repositorio base | Migración reversible; test de integración contra SQLite temporal | 1.5 |
| F0.4 | Esqueleto frontend | Vite + React + TypeScript, router, layout, cliente API, TanStack Query, pantalla de login con datos mock | Build de producción sin warnings; llamada a `/health` visible en pantalla | 1.5 |
| F0.5 | Calidad y CI | Ruff, mypy, pytest, vitest, pre-commit y pipeline `lint + test + build` | Pipeline verde; falla si baja la cobertura mínima acordada | 1 |
| F0.6 | Entorno ejecutable | `docker compose up` levanta API + web + seed mínimo, más `.env.example` y comando único de arranque | Un desarrollador nuevo levanta el proyecto siguiendo el README sin ayuda | 1 |
| F0.7 | Respaldos | Script de backup y restore + prueba de restauración documentada | Se restaura un respaldo en una carpeta limpia y el sistema arranca con los datos | 0.5 |

**Salida verificable:** `docker compose up` deja API y web funcionando, CI verde con al menos un test por capa, y un restore ejecutado de verdad.

**Hecho hasta ahora:** F0.1 (ADRs), F0.2 (esqueleto backend), F0.3 (capa de datos), F0.4 (esqueleto frontend), F0.5 (calidad y CI) y F0.7 (respaldos) cerrados el 2026-12-09. Ver `docs/estado/ESTADO_ACTUAL.md`.

**Escrito pero NO verificado:** F0.6 (`Dockerfile.api`, `Dockerfile.web`, `nginx.conf`, `compose.yaml`). En la máquina de desarrollo no hay Docker instalado, así que `docker compose up` nunca se ejecutó. No se marca como hecho hasta que alguien lo corra y lo confirme.

**Riesgo principal:** subestimar F0.3 (pragmas + Unit of Work). Es donde se define si multi-tenancy por fila es seguro.

---

## 3. Fase 1 — Identidad y alcance

**Objetivo:** saber quién es cada usuario, en qué establecimiento y año opera, qué puede hacer, qué queda registrado, y permitir que personas sin cuenta firmen y asistan mediante enlace temporal.

**Desbloquea:** T2.4 (firma de asistencia en reuniones) y T5.4 (firma de entrevistas), que reutilizan F1.6 y F1.7 en vez de reconstruirlas.

### 3.1 Slices

| ID | Historia de usuario | Criterio de aceptación | Días |
|---|---|---|---|
| F1.1 | Como administrador quiero crear un establecimiento y un año escolar y declararlo activo, para operar el ciclo anual | Solo un año activo por establecimiento; cerrar un año lo deja en solo lectura y conserva historial; crear uno nuevo no copia datos | 2 |
| F1.2 | Como usuario quiero iniciar y cerrar sesión de forma segura | Contraseña con Argon2id; access de 15 min; refresh de 7 días rotativo y revocable en base; bloqueo tras N intentos fallidos; logout invalida el refresh | 2 |
| F1.3 | Como administrador quiero asignar roles a usuarios dentro de un establecimiento | Denegado por defecto; ninguna consulta devuelve registros de otro establecimiento; probado con al menos 5 roles | 3 |
| F1.4 | Como directivo quiero saber quién hizo qué y cuándo | Registro append-only (sin update ni delete); filtros por entidad, usuario y fecha; incluye usuario, establecimiento, año, acción, entidad afectada e IP | 1.5 |
| F1.5 | Como administrador quiero gestionar usuarios y roles desde la interfaz | Login, listado de usuarios, asignación de rol, selector de establecimiento y año activo | 0.5 |
| F1.6.1 | Como docente quiero generar un QR para que los alumnos registren asistencia a una salida | Token de vida corta, un solo uso, revocable, con límite de intentos; el docente cierra la sesión y el listado queda consolidado | 2 |
| F1.6.2 | Como responsable de plan local quiero que los asistentes firmen su asistencia a la reunión | RUN validado con módulo 11; firma asociada al acta; se impide firmar dos veces con el mismo RUN | 1.5 |
| F1.6.3 | Como profesor jefe quiero que el apoderado firme la entrevista | Firma en pantalla o por enlace temporal; el enlace expira y no se reutiliza; la firma queda evidenciada | 1.5 |
| F1.7 | Como sistema quiero que toda firma deje evidencia verificable | Registro con hash SHA-256, timestamp UTC, IP, dispositivo, método y token usado; reutilizable por F1.6.x y Fase 5 | 1 |
| F1.8 | Como responsable de calidad quiero que la seguridad esté probada | Matriz RBAC parametrizada; tests de token expirado, reutilizado y revocado; e2e de los 3 flujos públicos | incluido |

### 3.2 Orden de ejecución

```
F1.1 → F1.2 → F1.3 → F1.4 → F1.5
                        └→ F1.7 → F1.6.1 → F1.6.2 → F1.6.3 → F1.8
```

F1.7 va antes que las tres variantes de acceso público porque las tres dependen del mismo registro de evidencia.

### 3.3 Salida verificable

Demo de punta a punta: el administrador crea establecimiento y año, invita a un docente, el docente inicia sesión, genera un QR de salida, tres alumnos firman, el docente cierra la sesión, y todo queda visible en el log de auditoría con evidencia de firma.

---

## 4. Fases 2 a 6 — Esbozo con dependencias

El detalle al nivel de la Fase 1 se escribe al iniciar cada fase. Aquí queda el recorte y el orden.

### Fase 2 — Catálogo PME y planes locales (10-12 días)

| ID | Entrega | Criterio de aceptación |
|---|---|---|
| T2.0.1 | Cursos del año escolar | CRUD por establecimiento y año; nombre único dentro del año; no se escribe en un año cerrado; alcance obligatorio |
| T2.0.2 | Estudiantes | CRUD por año y curso; RUN válido (módulo 11) y único dentro del año; el curso debe ser del mismo año |
| T2.0.3 | Apoderados y vínculo | CRUD de apoderados; vínculo N:M con parentesco y titular; un estudiante puede tener varios; sin duplicados |
| T2.1 | Catálogo de los **58** estándares oficiales (4 dimensiones, 12 subdimensiones) con trazabilidad a la página del PDF y validación funcional | |
| T2.2 | Selección anual de estándares e indicadores priorizados | |
| T2.3 | CRUD de acciones PME con metas, responsables, plazos, presupuesto y **requisito** de evidencia (sin adjuntos todavía) | |
| T2.4 | Planes locales, reuniones, acuerdos y firma de asistencia reutilizando F1.6.2 | |

T2.0 se parte en tres slices verticales porque cubre cuatro entidades y un vínculo. Cada uno cierra con migración, dominio, caso de uso, API, pantalla, pruebas y demo. La nómina completa (T2.0.3) desbloquea la validación del RUN de F1.6.

**Depende de:** Fase 0, Fase 1 (F1.1 año escolar, F1.6.2 firma, F1.7 evidencia).
**Desbloquea:** Fase 3 (talleres vinculados a acciones), Fase 4 (nómina para DIA) y Fase 6 (expediente).

### Fase 3 — Talleres, instrumentos y validación UTP (12-14 días)

| ID | Entrega | Criterio de aceptación |
|---|---|---|
| T3.1 | Gestión de talleres y salidas pedagógicas vinculados a acciones PME | CRUD de talleres (`TALLER`/`SALIDA`) por año, ligados a una acción PME del mismo año; fechas coherentes; año cerrado en solo lectura; permiso `talleres.editar` (DOCENTE y SOSTENEDOR) |
| T3.2 | Constructor de checklists cuantificables y rúbricas, con versionado del instrumento | Criterios con puntaje y niveles; cada versión nace en `BORRADOR`; no se edita una versión ya usada |
| T3.3 | Flujo de validación UTP: `BORRADOR → EN_REVISION → OBSERVADO / VALIDADO` con trazabilidad de quién validó | Transiciones válidas únicamente; quién y cuándo en auditoría; `talleres.validar` |
| T3.4 | Registro de asistencia con check-in QR y evaluación por habilidades con cálculo de `% de logro` | Asistencia reutiliza F1.6/F1.7; evaluación por criterios de la versión validada; logro calculado en dominio |

**Depende de:** Fase 2 (T2.0 nómina, T2.3 acciones).
**Desbloquea:** Fase 5 (alertas por habilidad), Fase 6 (instrumentos validados como evidencia).

### Fase 4 — Ingesta Appoderado, DIA y comparativas (14-16 días)

| ID | Entrega | Criterio de aceptación |
|---|---|---|
| T4.1 | Importador CSV/XLSX con mapeo flexible de columnas, plantillas reutilizables y previsualización antes de guardar | Lee CSV (`;` o `,`) y XLSX; plantillas por establecimiento; previsualización con errores por fila; confirmar solo si no hay filas inválidas; vínculo por RUN a estudiante del año; permisos `academico.importar`/`academico.leer` |
| T4.2 | Gestión de los 3 hitos DIA (inicial, intermedio, final) por estudiante y por curso | Un resultado por estudiante, hito y año; puntaje por indicador o global; año cerrado en solo lectura |
| T4.3 | Agregaciones comparativas: estudiante vs. sí mismo, curso vs. curso, nivel vs. nivel | Funciones de dominio/caso de uso con tests; sin interfaz |
| T4.4 | Visualización interactiva en React de las tres comparativas, con filtros y exportación | Gráficas por comparativa con filtros de año/curso y exportación |

T4.3 y T4.4 se separan porque la agregación es negocio testeable y la visualización es una superficie de producto distinta.

**Depende de:** Fase 2 (nómina y cursos).
**Desbloquea:** Fase 5 (alertas sobre datos ingeridos).

### Fase 5 — Alertas, psicosocial, convivencia y entrevistas (12-14 días)

| ID | Entrega | Criterio de aceptación |
|---|---|---|
| T5.0 | Configuración de reglas de alerta (umbral, tipo, destinatario, activación por año) | CRUD de reglas por establecimiento y año con `tipo`, `operador`, `umbral` 0..100, `destinatario` por rol y `activa`; nombre único por año; filtros por tipo/destinatario/estado; año cerrado en solo lectura; permisos `alertas.editar`/`alertas.leer`; auditoría `regla_alerta.*`; pantalla `/alertas` |
| T5.1 | Motor de reglas y alertas automáticas sobre Appoderado, DIA, habilidades y convivencia, con sugerencia del manual de buenas prácticas | Evalúa reglas activas del año contra datos de estudiantes/cursos; genera alertas con estado y destinatario por rol; evita duplicados por regla/período; sugiere estrategias del Manual (requiere fuente propia) |
| T5.2 | Derivación y seguimiento psicosocial con acceso restringido por campo y auditoría de lectura | Fichas en tablas separadas con permisos `psicosocial.*`, campos clínicos fuera de listados generales, auditoría de lectura y seguimiento de estados; cifrado en reposo según ADR-008 (pendiente validación legal) |
| T5.3 | Convivencia formativa y medidas reparadoras con seguimiento | Registros con estudiante, medida formativa/reparadora, responsable, fechas y seguimiento; permisos `convivencia.*`; año cerrado en solo lectura; auditoría |
| T5.4 | Libro digital de entrevistas con compromisos, fechas de seguimiento y firma (reutiliza F1.6.3 y F1.7) | Entrevistas por estudiante/apoderado con compromisos, fechas de seguimiento y firma presencial o por enlace reutilizando F1.6.3/F1.7; auditoría y permisos por rol |

**Depende de:** Fase 4 (datos), Fase 1 (firma), ADR-008 (datos sensibles).

### Fase 6 — Evidencias, dashboards y expediente (10-12 días)

| ID | Entrega |
|---|---|
| T6.1 | Repositorio central de evidencias con almacenamiento abstraído y hash de integridad |
| T6.2 | Dashboards por rol con indicadores PME, estado de alertas y comparativas clave |
| T6.3a | Generación de expediente en PDF |
| T6.3b | Empaquetado ZIP con manifiesto y hash |
| T6.3c | Verificación de integridad del expediente |

**Depende de:** todas las anteriores.

---

## 5. Workstreams transversales

Tareas continuas, no pertenecen a una fase y no se cierran nunca.

| Workstream | Compromiso permanente |
|---|---|
| **Seguridad** | Denegado por defecto; revisión de permisos en cada PR; dependencias sin vulnerabilidades críticas; secretos fuera del repositorio |
| **Testing** | Todo slice con test de camino feliz y de error; e2e de los flujos públicos; un test de regresión por bug corregido |
| **Datos** | Toda entidad transaccional con `establecimiento_id` y `anio_escolar_id`; soft delete donde corresponda; migraciones siempre reversibles |
| **DevOps** | Pipeline verde obligatorio; respaldo diario; restore probado mensualmente |
| **UX** | Toda pantalla con estados de carga, vacío, error y sin permiso; accesibilidad básica de formularios y foco |
| **Datos personales** | Acceso por campo en información sensible; auditoría de lectura; retención definida; consentimiento de apoderados documentado |

---

## 6. Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Fuga de alcance multi-tenancy (un colegio ve datos de otro) | Crítico | Scoping forzado en la capa de repositorio, no en cada endpoint; test de aislamiento en F1.3 |
| SQLite con un solo escritor y ráfagas de firma QR | Alto | ADR-010: medir escritores concurrentes; SQLAlchemy agnóstico de dialecto para migrar a Postgres |
| Datos clínicos de menores mal protegidos | Crítico | ADR-008; acceso por campo, auditoría de lectura, cifrado en reposo |
| Formato de archivo Appoderado cambia entre colegios | Alto | Mapeo flexible + plantillas + previsualización antes de guardar (T4.1) |
| Catálogo de estándares mal cargado | Alto | Validación funcional contra el PDF oficial y trazabilidad de cada registro a su fuente (ADR-014) |
| Interpretación de "firma" como documento legal | Medio | ADR-005: definir el techo como evidencia interna; no prometer firma electrónica avanzada |
| Comparativas que crecen sin control | Medio | T4.3 limitada a las tres comparativas del flujo 4; cualquier otra entra al backlog |

---

## 7. Registro de decisiones (ADR)

Cada decisión vive en su propio archivo en `docs/adr/`, con contexto, alternativas descartadas y criterios de aceptación. Se lee solo la que afecta la tarea en curso.

| ID | Tema | Decisión | Estado |
|---|---|---|---|
| [ADR-001](../adr/ADR-001-alcance-multi-establecimiento.md) | Multi-tenancy | Alcance por fila con `establecimiento_id` en tablas transaccionales | Aceptada |
| [ADR-002](../adr/ADR-002-anio-escolar.md) | Año escolar | Entidad propia con estado planificación/activo/cerrado; todo dato transaccional la referencia | Aceptada |
| [ADR-003](../adr/ADR-003-identificadores.md) | Identificadores | UUIDv7 en texto | Aceptada |
| [ADR-004](../adr/ADR-004-sesion-y-tokens.md) | Sesión | JWT de acceso corto + refresh persistido y revocable | Aceptada |
| [ADR-005](../adr/ADR-005-alcance-de-la-firma.md) | Firma | Evidencia interna (hash + metadatos), no firma electrónica avanzada | Propuesta |
| [ADR-006](../adr/ADR-006-presupuesto.md) | Presupuesto | Monto en CLP entero | Aceptada |
| [ADR-007](../adr/ADR-007-almacenamiento-de-archivos.md) | Archivos | Interfaz `FileStorage` con adaptador local y adaptador S3 | Aceptada |
| [ADR-008](../adr/ADR-008-datos-sensibles.md) | Datos sensibles | Acceso por campo, auditoría de lectura, cifrado en reposo | Propuesta |
| [ADR-009](../adr/ADR-009-portabilidad-de-base-de-datos.md) | Base de datos | SQLAlchemy agnóstico de dialecto, sin features exclusivas de SQLite | Aceptada |
| [ADR-010](../adr/ADR-010-concurrencia.md) | Concurrencia | SQLite como motor definitivo; expectativa de escritura a validar con prueba de carga | Aceptada |
| [ADR-011](../adr/ADR-011-accesos-publicos.md) | Accesos públicos | Enlace reutilizable, vencimiento absoluto y cierre manual | Aceptada |
| [ADR-012](../adr/ADR-012-evidencia-de-firma.md) | Evidencia de firma | Huella SHA-256 canónica, tabla append-only y verificación por recálculo | Aceptada |
| [ADR-013](../adr/ADR-013-revocacion-y-cookies.md) | Revocación | Denylist `jti`, marca por usuario y refresh en cookie HttpOnly | Aceptada |
| [ADR-014](../adr/ADR-014-catalogo-de-estandares.md) | Catálogo de estándares | 58 estándares del Decreto 27/2020 con página del PDF como trazabilidad | Aceptada |

**Cómo aprobar:** ver `docs/adr/README.md`. Un ADR solo pasa a `Aceptada` con revisión humana; ADR-005 y ADR-008 requieren criterio de negocio.

### Detalle de las decisiones de mayor impacto

**ADR-001 · Multi-tenancy por fila**
Todas las tablas transaccionales llevan `establecimiento_id`. El alcance se aplica en la capa de repositorio y en el Unit of Work, nunca por endpoint.
*Alternativa descartada:* una base por establecimiento. Impide que el Sostenedor consolide información de varios colegios, que es justamente su rol.
*Consecuencia:* una instalación on-premise simplemente tiene una sola fila de establecimiento. El respaldo sigue siendo un único archivo SQLite.

**ADR-002 · Año escolar**
Entidad `anio_escolar` con estados `PLANIFICACION`, `ACTIVO`, `CERRADO`, única activa por establecimiento. Cerrar un año lo deja en solo lectura. Crear uno nuevo no copia datos: copia estructura y catálogos.
*Motivo:* todo el dominio es anual (selección PME, tres hitos DIA, plan de acciones). Sin año escolar, el cambio de ciclo rompe consultas históricas y comparativas.

**ADR-005 · Alcance de la firma**
La firma se registra como evidencia interna: hash SHA-256 del documento, timestamp UTC, IP, dispositivo, método (pantalla o enlace) y token utilizado.
*Consecuencia:* sirve para auditoría y fiscalización interna, no como firma electrónica avanzada. Si el establecimiento necesita validez legal externa, es un requisito nuevo que entra al backlog.

**ADR-010 · Concurrencia con SQLite**
SQLite en modo WAL admite lecturas concurrentes pero un solo escritor. El caso límite es una salida pedagógica donde un curso completo firma a la vez. Antes de Fase 1 se define la expectativa real: cantidad de usuarios simultáneos, tamaño de curso y ventana de firma.

---

## 8. Matriz de trazabilidad

| Flujo funcional | Módulo backend | Entidades principales | Slices | Verificación |
|---|---|---|---|---|
| Gobernanza, roles y accesos públicos | `identity` | establecimientos, usuarios, roles, permisos, tokens, audit_logs | F0.*, F1.* | Matriz RBAC + e2e de los 3 flujos |
| Planificación estratégica y selección PME | `pme` | dimensiones, subdimensiones, estándares, pme_anual, acciones, planes_locales | Fase 2 | Catálogo validado + selección anual |
| Operación pedagógica, DIA y convivencia | `academic`, `workshop` | cursos, estudiantes, hitos_dia, instrumentos, evaluaciones | Fases 2-3 | Cálculo de `% de logro` |
| Motor de inteligencia, cruce y alertas | `analytics`, `alerts` | registros_academicos, resultados_dia, reglas_alerta, alertas | Fases 4-5 | Comparativas + disparo de regla |
| Trazabilidad, evidencias y rendición | `evidence` | evidencias_documentales, expedientes | Fases 1 y 6 | Hash verificable |

---

## 9. Control de avance

Se actualiza al cerrar cada slice. Un slice solo pasa a `Hecho` con el DoD completo.

| Fase | Slices | Hechos | Estado | Inicio | Cierre |
|---|---|---|---|---|---|
| 0 | 7 | 6 | F0.1-F0.5 y F0.7 hechos; F0.6 escrito sin verificar | 2026-12-09 | |
| 1 | 10 | 10 | Cerrada: F1.1-F1.8 (F1.6 en sus tres variantes) | 2026-12-11 | 2026-12-14 |
| 2 | 7 | 7 | Cerrada: T2.0-T2.4 (T2.0 en 3 sub-slices) | 2026-12-14 | 2026-12-14 |
| 3 | 4 | 4 | Cerrada: T3.1-T3.4 | 2026-12-14 | 2026-12-14 |
| 4 | 4 | 4 | Cerrada: T4.1-T4.4 | 2026-12-14 | 2026-12-15 |
| 5 | 5 | 2 | T5.0-T5.1 hechos, sigue T5.2 | 2026-12-15 | |
| 6 | 5 | 0 | No iniciada | | |

**Próximo paso inmediato:** revisar ADR-008 y ejecutar T5.2 (derivación y seguimiento psicosocial con acceso restringido por campo y auditoría de lectura).
