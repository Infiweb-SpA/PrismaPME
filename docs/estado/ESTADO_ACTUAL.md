# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 1 en curso: hay sesión real (Argon2id + refresh rotativo) y las rutas de negocio están protegidas; falta el modelo de roles.

## Fase actual

**Fase 1 — Identidad y alcance.** Último slice cerrado: **F1.2** (sesión y tokens).
Siguiente slice: **F1.3** (roles y permisos).

## Últimos avances

1. `2026-12-11 11:20` — Sesión con Argon2id, refresh rotativo y bloqueo por intentos → `bitacora/2026-12-11-1120-sesion.md`
2. `2026-12-11 11:12` — Establecimientos y año escolar con regla de un solo activo → `bitacora/2026-12-11-1112-establecimientos.md`
3. `2026-12-09 15:36` — Respaldos verificados con prueba de restauración → `bitacora/2026-12-09-1536-respaldos-verificados-con-prueba-de-restauracion.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 6 | Cerrada salvo F0.6 (sin verificar Docker) |
| 1 — Identidad y alcance | 10 | 2 | En curso: sigue F1.3 |
| 2 — Catálogo PME y planes locales | 5 | 0 | No iniciada |
| 3 — Talleres e instrumentos | 4 | 0 | No iniciada |
| 4 — Ingesta DIA y comparativas | 4 | 0 | No iniciada |
| 5 — Alertas y convivencia | 5 | 0 | No iniciada |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**F1.3 — roles y permisos.** Tablas de rol, permiso y asignación por establecimiento; denegación por defecto; el alcance se aplica en la capa de repositorio.

Hoy **cualquier usuario autenticado puede todo**: el modelo no tiene roles todavía. No invitar usuarios reales hasta cerrar F1.3.

## Credenciales de demostración

`director@liceo.cl` / `demo1234`. Las crea el seed:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m prismapme.infrastructure.db.demo
```

## Superficie actual

| Ruta | Acceso |
|---|---|
| `GET /health`, `GET /version` | Público |
| `POST /api/auth/login` | Público |
| `POST /api/auth/refresh` | Público (el refresh token es la credencial) |
| `POST /api/auth/logout` | Público e idempotente |
| `GET /api/auth/yo` | Bearer |
| `/api/establecimientos/**` | Bearer, **sin roles todavía** |
| Pantallas `/establecimientos` | Requieren sesión |
| Pantalla `/login` | Real, contra la API |

## Reglas vigentes

- Un solo año `ACTIVO` por establecimiento; año `CERRADO` en solo lectura.
- RUT validado con módulo 11.
- 5 intentos fallidos bloquean la cuenta 15 minutos.
- El refresh rota en cada uso; reusar uno revocado cierra todas las sesiones.
- Fuera del entorno `local`, la aplicación no arranca con el secreto JWT de desarrollo.

## Cómo levantarlo

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m prismapme.infrastructure.db.demo
.\.venv\Scripts\python.exe -m uvicorn prismapme.main:app --reload --port 8000
```

```powershell
cd frontend
npm run dev
```

En VS Code: `F5` → **Todo: API + Frontend**.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest            # 90 pruebas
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
- **Sin RBAC**: cualquier usuario autenticado puede todo.
- **Tokens en `localStorage`**: un XSS podría leerlos; se revisará con la política de cabeceras.
- Prueba de carga de escritura (ADR-010) pendiente antes de F1.6.

## Última actualización

`2026-12-11 11:20` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
