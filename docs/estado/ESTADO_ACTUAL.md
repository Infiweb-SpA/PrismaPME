# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 1 en curso: establecimientos y año escolar operativos de punta a punta, todavía **sin autenticación**.

## Fase actual

**Fase 1 — Identidad y alcance.** Último slice cerrado: **F1.1** (establecimientos y año escolar).
Siguiente slice: **F1.2** (sesión y tokens).

## Últimos avances

1. `2026-12-11 11:12` — Establecimientos y año escolar con regla de un solo activo → `bitacora/2026-12-11-1112-establecimientos.md`
2. `2026-12-09 15:36` — Respaldos verificados con prueba de restauración → `bitacora/2026-12-09-1536-respaldos-verificados-con-prueba-de-restauracion.md`
3. `2026-12-09 15:28` — Vitest, pre-commit y CI con tres jobs → `bitacora/2026-12-09-1528-vitest-pre-commit-y-ci.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 6 | Cerrada salvo F0.6 (sin verificar Docker) |
| 1 — Identidad y alcance | 10 | 1 | En curso: sigue F1.2 |
| 2 — Catálogo PME y planes locales | 5 | 0 | No iniciada |
| 3 — Talleres e instrumentos | 4 | 0 | No iniciada |
| 4 — Ingesta DIA y comparativas | 4 | 0 | No iniciada |
| 5 — Alertas y convivencia | 5 | 0 | No iniciada |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**F1.2 — sesión y tokens.** Argon2id, access de 15 minutos, refresh rotativo revocable, bloqueo por intentos fallidos y logout. Al cerrarlo, **hay que proteger `/api/establecimientos`** (hoy está abierto).

## Superficie actual

| Ruta | Estado |
|---|---|
| `GET /health`, `GET /version` | Públicos por diseño |
| `GET/POST /api/establecimientos` | **Sin autenticación** hasta F1.2 |
| `GET/POST/PATCH /api/establecimientos/{id}/anios` y `/activar`, `/cerrar` | **Sin autenticación** hasta F1.2 |
| Pantalla `/login` | Simulada (clave `demo`), se reemplaza en F1.2 |
| Pantalla `/establecimientos` | Funcional contra la API real |

## Reglas de negocio ya vigentes

- Un solo año `ACTIVO` por establecimiento; activar otro devuelve 409.
- Un año `CERRADO` es de solo lectura y no se puede reactivar.
- RUT validado con módulo 11 y guardado normalizado (`76543210-3`).
- Toda consulta de datos de un establecimiento pasa por `Alcance`; no se puede construir el repositorio sin él.

## Cómo levantarlo

```powershell
.\.venv\Scripts\python.exe -m uvicorn prismapme.main:app --reload --port 8000
```

```powershell
cd frontend
npm run dev
```

En VS Code: `F5` → **Todo: API + Frontend**. Antes de usar la base: `.\.venv\Scripts\python.exe -m alembic upgrade head`.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest            # 73 pruebas
cd frontend; npm run test; npm run build; cd .. # 16 pruebas + build
python scripts/verificar_proyecto.py
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

## Decisiones pendientes

| ADR | Tema | Requiere |
|---|---|---|
| ADR-005 | Alcance legal de la firma | **Negocio** |
| ADR-008 | Datos sensibles de menores | **Negocio y legal** |

Aceptadas: ADR-001 (alcance por establecimiento), ADR-002 (año escolar), ADR-003 (UUIDv7), ADR-004 (JWT + refresh), ADR-006 (CLP entero), ADR-007 (almacenamiento local/S3), ADR-009 (SQLAlchemy agnóstico) y ADR-010 (**SQLite como motor definitivo**).

## Bloqueos

- **Docker no instalado**: F0.6 escrito pero sin verificar.
- **Sin autenticación hasta F1.2**: no exponer la API fuera de desarrollo.
- Prueba de carga de escritura (ADR-010) pendiente antes de F1.6.

## Última actualización

`2026-12-11 11:12` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
