# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 1 en curso: sesión, roles por establecimiento y auditoría inmutable funcionando. Falta la pantalla de administración y los accesos públicos.

## Fase actual

**Fase 1 — Identidad y alcance.** Último slice cerrado: **F1.4** (auditoría).
Siguiente slice: **F1.5** (pantalla de administración).

## Últimos avances

1. `2026-12-14 11:29` — Auditoría append-only con disparadores y consulta filtrable → `bitacora/2026-12-14-1129-auditoria.md`
2. `2026-12-14 11:20` — RBAC con cinco roles y denegación por defecto → `bitacora/2026-12-14-1120-rbac.md`
3. `2026-12-11 11:20` — Sesión con Argon2id, refresh rotativo y bloqueo por intentos → `bitacora/2026-12-11-1120-sesion.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 6 | Cerrada salvo F0.6 (sin verificar Docker) |
| 1 — Identidad y alcance | 10 | 4 | En curso: sigue F1.5 |
| 2 — Catálogo PME y planes locales | 5 | 0 | No iniciada |
| 3 — Talleres e instrumentos | 4 | 0 | No iniciada |
| 4 — Ingesta DIA y comparativas | 4 | 0 | No iniciada |
| 5 — Alertas y convivencia | 5 | 0 | No iniciada |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**F1.5 — pantalla de administración.** Listado y alta de usuarios, asignación de roles por establecimiento y selector de establecimiento/año activo. La API de roles ya existe; falta la interfaz y el alta de usuarios.

## Modelo de roles vigente

| Rol | Alcance típico |
|---|---|
| `SOSTENEDOR` | Todos los permisos; queda asignado a quien crea el establecimiento |
| `DIRECTOR` | PME, comparativas, evidencias, auditoría |
| `UTP` | Validación de instrumentos, DIA, carga académica |
| `DOCENTE` | Talleres, asistencia, convivencia; sin administración |
| `PSICOSOCIAL` | Derivaciones, fichas y convivencia |

20 permisos `recurso.accion`. Sin asignación de rol **no hay permisos**.

## Auditoría

Toda acción sensible deja un registro inmutable en `audit_logs`:

`establecimiento.creado` · `anio.creado|actualizado|activado|cerrado` · `rol.asignado|revocado` · `sesion.iniciada|fallida|cerrada`

Consulta: `GET /api/auditoria?establecimiento_id=…` (permiso `auditoria.leer`). `UPDATE` y `DELETE` los bloquean disparadores de la base.

## ⚠️ Al actualizar una base existente

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m prismapme.infrastructure.db.demo
```

Credenciales de demostración: `director@liceo.cl` / `demo1234`.

## Cómo levantarlo

```powershell
.\.venv\Scripts\python.exe -m uvicorn prismapme.main:app --reload --port 8000
```

```powershell
cd frontend; npm run dev
```

En VS Code: `F5` → **Todo: API + Frontend**.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest            # 118 pruebas
cd frontend; npm run test; npm run typecheck; npm run build; cd ..   # 21 pruebas
python scripts/verificar_proyecto.py
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

## Decisiones pendientes

| ADR | Tema | Requiere |
|---|---|---|
| ADR-005 | Alcance legal de la firma | **Negocio** |
| ADR-008 | Datos sensibles de menores | **Negocio y legal** |

Aceptadas: ADR-001 a ADR-004, ADR-006, ADR-007, ADR-009 y ADR-010 (SQLite como motor definitivo).

## Bloqueos y deuda anotada

- **Docker no instalado**: F0.6 escrito pero sin verificar.
- **Sin pantalla de usuarios**: la API de roles existe, la interfaz llega en F1.5.
- **Sin alta de usuarios por API**: los usuarios se crean solo por seed o script (F1.5).
- **Auditoría sin retención**: crece indefinidamente; definir política (junto con ADR-008).
- **Tokens en `localStorage`**: un XSS podría leerlos.
- Prueba de carga de escritura (ADR-010) pendiente antes de F1.6.

## Última actualización

`2026-12-14 11:29` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
