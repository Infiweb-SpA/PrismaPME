# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 0 en curso: backend con `/health`, base de datos con migraciones reversibles y aislamiento por establecimiento verificado. Falta el frontend.

## Fase actual

**Fase 0 — Fundaciones técnicas.** Último slice cerrado: **F0.3** (capa de datos).
Siguiente slice: **F0.4** (esqueleto frontend React + TypeScript).

## Últimos avances

1. `2026-12-09 15:07` — Capa de datos con SQLAlchemy, Alembic y alcance obligatorio → `bitacora/2026-12-09-1507-capa-de-datos.md`
2. `2026-12-09 14:56` — Esqueleto backend FastAPI con convención de errores y pruebas → `bitacora/2026-12-09-1456-esqueleto-backend.md`
3. `2026-12-09 14:45` — ADRs de Fase 0 redactados y sistema de continuidad → `bitacora/2026-12-09-1445-adr-fase-0.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 3 | En curso: sigue F0.4 |
| 1 — Identidad y alcance | 10 | 0 | No iniciada |
| 2 — Catálogo PME y planes locales | 5 | 0 | No iniciada |
| 3 — Talleres e instrumentos | 4 | 0 | No iniciada |
| 4 — Ingesta DIA y comparativas | 4 | 0 | No iniciada |
| 5 — Alertas y convivencia | 5 | 0 | No iniciada |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**F0.4 — esqueleto frontend.** Vite + React + TypeScript, router, layout, cliente API, TanStack Query y pantalla de login con datos mock.

Al terminarlo se debe poder: levantar la interfaz, ver el estado del backend en `/health` desde la pantalla, y compilar con `npm run build` sin advertencias.

## Base de datos

Ya existe un esquema real que F1.1 reutiliza:

- `establecimiento` — entidad raíz, global (no sujeta a alcance).
- `anio_escolar` — con `establecimiento_id`, estado `PLANIFICACION/ACTIVO/CERRADO` y unicidad por nombre dentro del establecimiento.

Regla vigente: **ningún repositorio de una entidad con `establecimiento_id` se construye sin `Alcance`**. Está impuesto en código y cubierto por pruebas.

## Decisiones pendientes

| ADR | Tema | Requiere |
|---|---|---|
| ADR-005 | Firma como evidencia interna | **Negocio** |
| ADR-008 | Datos sensibles de menores | **Negocio y legal** |
| ADR-010 | Escritores concurrentes esperados | **Negocio** |

Aceptadas: ADR-001, 002, 003, 004, 006, 007 y 009.

## Bloqueos

- **F0.6** (docker compose) no se puede verificar: Docker no está instalado en la máquina de desarrollo.
- ADR-010 debe resolverse antes de F1.1: decide si se queda en SQLite o se migra a Postgres antes de construir el CRUD.
- ADR-005 y ADR-008 bloquean la Fase 5, no la Fase 0.

## Verificación

```powershell
python scripts/verificar_proyecto.py
```

Comprueba archivos obligatorios, secciones de este documento, formato y frescura de la bitácora, coherencia de IDs entre plan y backlog, integridad de los ADR y enlaces relativos.

Para validar el propio verificador:

```powershell
python scripts/verificar_proyecto.py --autoprueba
```

Para la aplicación:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
```

Para la base de datos:

```powershell
$env:PRISMAPME_DATABASE_URL='sqlite:///./prismapme.sqlite3'
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check
```

## Última actualización

`2026-12-09 15:07` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
