# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 1 casi cerrada: sesión, roles, auditoría y administración de usuarios funcionando. Faltan los accesos públicos con QR y la evidencia de firma.

## Fase actual

**Fase 1 — Identidad y alcance.** Último slice cerrado: **F1.5** (administración).
Siguiente slice: **F1.6** (accesos públicos).

## Últimos avances

1. `2026-12-14 11:33` — Administración de usuarios y selector de establecimiento → `bitacora/2026-12-14-1133-usuarios.md`
2. `2026-12-14 11:29` — Auditoría append-only con disparadores y consulta filtrable → `bitacora/2026-12-14-1129-auditoria.md`
3. `2026-12-14 11:20` — RBAC con cinco roles y denegación por defecto → `bitacora/2026-12-14-1120-rbac.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 6 | Cerrada salvo F0.6 (sin verificar Docker) |
| 1 — Identidad y alcance | 10 | 5 | En curso: sigue F1.6 |
| 2 — Catálogo PME y planes locales | 5 | 0 | No iniciada |
| 3 — Talleres e instrumentos | 4 | 0 | No iniciada |
| 4 — Ingesta DIA y comparativas | 4 | 0 | No iniciada |
| 5 — Alertas y convivencia | 5 | 0 | No iniciada |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**F1.6 — accesos públicos (el slice más grande de la fase).** Tokens temporales firmados y QR para: asistencia a salidas pedagógicas, firma de asistencia a reuniones de planes locales y firma de entrevistas de apoderados. Incluye expiración, un solo uso, revocación y límite de intentos.

Después: **F1.7** (evidencia de firma: hash, timestamp, IP, dispositivo) y **F1.8** (suite de seguridad).

## Pantallas disponibles

| Ruta | Qué hace |
|---|---|
| `/login` | Sesión real contra la API |
| `/` | Estado de la API |
| `/establecimientos` | Alta de establecimiento, años y activación/cierre |
| `/usuarios` | Cuentas, activar/desactivar y roles por establecimiento |

Cabecera: selector de establecimiento activo y año escolar `ACTIVO`.

## Modelo de roles

`SOSTENEDOR` · `DIRECTOR` · `UTP` · `DOCENTE` · `PSICOSOCIAL`, con 20 permisos `recurso.accion`. Sin asignación de rol **no hay permisos**. Quien crea un establecimiento queda como `SOSTENEDOR` de él.

## Auditoría

`audit_logs` es append-only por disparadores de base. Acciones registradas: establecimiento, año escolar, roles, usuarios y sesión (incluye login fallido).

## ⚠️ Al actualizar una base existente

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m prismapme.infrastructure.db.demo
```

Credenciales de demostración: `director@liceo.cl` / `demo1234`.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest            # 125 pruebas
cd frontend; npm run test; npm run typecheck; npm run build; cd ..   # 25 pruebas
python scripts/verificar_proyecto.py
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

## Decisiones pendientes

| ADR | Tema | Requiere |
|---|---|---|
| ADR-005 | Alcance legal de la firma | **Negocio** |
| ADR-008 | Datos sensibles de menores | **Negocio y legal** |

Aceptadas: ADR-001 a ADR-004, ADR-006, ADR-007, ADR-009 y ADR-010 (SQLite como motor definitivo).

## Bloqueos

| Pendiente | Motivo / cuándo |
|---|---|
| **F0.6 Docker** | No hay Docker instalado en la máquina de desarrollo. Escrito, sin verificar |
| **F1.6 accesos públicos** | Siguiente slice; requiere diseño de tokens de un solo uso |
| **F1.7 evidencia de firma** | Depende de F1.6. Además ADR-005 define su alcance legal |
| **F1.8 suite de seguridad** | Depende de F1.6 y F1.7 |
| **ADR-005 firma legal** | Decisión de negocio, no técnica |
| **ADR-008 datos de menores** | Decisión legal; condiciona el modelo de Fase 5 |
| **Auditoría sin retención** | Crece indefinidamente; definir política con ADR-008 |
| **Sin recuperar/cambiar clave** | No estaba en F1.2-F1.5; hoy la clave la fija el administrador |
| **Sin paginación en usuarios** | El listado es completo; suficiente por ahora |
| **Tokens en `localStorage`** | Un XSS podría leerlos; revisar junto con CSP |
| **Prueba de carga SQLite** | Antes de F1.6 (firmas en ráfaga, ADR-010) |
| **Cobertura mínima** | Sin umbral acordado |

## Última actualización

`2026-12-14 11:33` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
