# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 0 en curso: el backend ya arranca con `/health` y `/version`, con errores uniformes y 10 pruebas en verde. No hay base de datos ni frontend todavía.

## Fase actual

**Fase 0 — Fundaciones técnicas.** Último slice cerrado: **F0.2** (esqueleto backend).
Siguiente slice: **F0.3** (capa de datos: SQLAlchemy, Alembic y pragmas).

## Últimos avances

1. `2026-12-09 14:56` — Esqueleto backend FastAPI con convención de errores y pruebas → `bitacora/2026-12-09-1456-esqueleto-backend.md`
2. `2026-12-09 14:45` — ADRs de Fase 0 redactados y sistema de continuidad → `bitacora/2026-12-09-1445-adr-fase-0.md`
3. `2026-12-09 14:40` — Plan de ejecución por slices y backlog recortado → `bitacora/2026-12-09-1440-plan-de-ejecucion.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 2 | En curso: sigue F0.3 |
| 1 — Identidad y alcance | 10 | 0 | No iniciada |
| 2 — Catálogo PME y planes locales | 5 | 0 | No iniciada |
| 3 — Talleres e instrumentos | 4 | 0 | No iniciada |
| 4 — Ingesta DIA y comparativas | 4 | 0 | No iniciada |
| 5 — Alertas y convivencia | 5 | 0 | No iniciada |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**F0.3 — capa de datos.** SQLAlchemy 2.0, Alembic baseline, pragmas `journal_mode=WAL` y `foreign_keys=ON`, Unit of Work y repositorio base aplicando el alcance por establecimiento (ADR-001) y por año escolar (ADR-002).

Al terminarlo se debe poder: crear la base, correr `alembic upgrade head` y `downgrade base`, y tener un test de integración contra SQLite temporal.

## Decisiones pendientes

| ADR | Tema | Requiere |
|---|---|---|
| ADR-005 | Firma como evidencia interna | **Negocio** |
| ADR-008 | Datos sensibles de menores | **Negocio y legal** |
| ADR-010 | Escritores concurrentes esperados | **Negocio** |

Aceptadas: ADR-001, 002, 003, 004, 006, 007 y 009.

## Bloqueos

- **F0.6** (docker compose) no se puede verificar: Docker no está instalado en la máquina de desarrollo.
- ADR-005 y ADR-008 bloquean la Fase 5 (psicosocial y firma), no la Fase 0.
- ADR-010 debe resolverse antes de F1.1, porque decide si se queda en SQLite.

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

## Última actualización

`2026-12-09 14:56` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
