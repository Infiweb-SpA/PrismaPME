# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 1 en curso: sesión real, roles por establecimiento y denegación por defecto. Falta la auditoría y la pantalla de administración.

## Fase actual

**Fase 1 — Identidad y alcance.** Último slice cerrado: **F1.3** (RBAC).
Siguiente slice: **F1.4** (auditoría append-only).

## Últimos avances

1. `2026-12-14 11:20` — RBAC con cinco roles y denegación por defecto → `bitacora/2026-12-14-1120-rbac.md`
2. `2026-12-11 11:20` — Sesión con Argon2id, refresh rotativo y bloqueo por intentos → `bitacora/2026-12-11-1120-sesion.md`
3. `2026-12-11 11:12` — Establecimientos y año escolar con regla de un solo activo → `bitacora/2026-12-11-1112-establecimientos.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 6 | Cerrada salvo F0.6 (sin verificar Docker) |
| 1 — Identidad y alcance | 10 | 3 | En curso: sigue F1.4 |
| 2 — Catálogo PME y planes locales | 5 | 0 | No iniciada |
| 3 — Talleres e instrumentos | 4 | 0 | No iniciada |
| 4 — Ingesta DIA y comparativas | 4 | 0 | No iniciada |
| 5 — Alertas y convivencia | 5 | 0 | No iniciada |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**F1.4 — auditoría.** `audit_logs` append-only (sin update ni delete) con usuario, establecimiento, año, acción, entidad, IP e identificador de petición; consulta filtrable.

Hoy no queda registro de quién asignó un rol ni de quién creó un año escolar.

## Modelo de roles vigente

| Rol | Alcance típico |
|---|---|
| `SOSTENEDOR` | Todos los permisos. Queda asignado a quien crea el establecimiento |
| `DIRECTOR` | PME, comparativas, evidencias y auditoría |
| `UTP` | Validación de instrumentos, DIA y carga académica |
| `DOCENTE` | Talleres, asistencia, convivencia; sin administración |
| `PSICOSOCIAL` | Derivaciones, fichas y convivencia |

20 permisos con forma `recurso.accion`. Sin asignación de rol **no hay permisos**: un usuario recién creado no ve nada.

## ⚠️ Al actualizar una base existente

Aplica la migración `0003` y vuelve a ejecutar el seed, o los usuarios quedarán sin roles y sin acceso:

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

## Superficie actual

| Ruta | Acceso |
|---|---|
| `GET /health`, `GET /version` | Público |
| `/api/auth/*` | Login, refresh y logout públicos; `/yo` con sesión |
| `GET /api/establecimientos` | `nucleo.leer`; devuelve solo los asignados |
| `POST /api/establecimientos` | `nucleo.crear` global |
| `/{id}/anios` | `nucleo.leer` / `nucleo.crear` / `nucleo.editar` |
| `/{id}/usuarios[/…/roles]` | `usuarios.leer` / `usuarios.administrar` |

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest            # 106 pruebas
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
- **Sin auditoría**: no hay registro de cambios (F1.4, siguiente).
- **Sin pantalla de usuarios**: la API de roles existe, la UI llega en F1.5.
- **Tokens en `localStorage`**: un XSS podría leerlos.
- Prueba de carga de escritura (ADR-010) pendiente antes de F1.6.

## Última actualización

`2026-12-14 11:20` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
