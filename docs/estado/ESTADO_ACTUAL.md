# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 0 casi cerrada: backend, base de datos, frontend y CI funcionando. Faltan el entorno en contenedor (F0.6) y respaldos (F0.7).

## Fase actual

**Fase 0 — Fundaciones técnicas.** Último slice cerrado: **F0.5** (vitest, pre-commit y CI).
Siguiente slice: **F0.6** (entorno ejecutable con `docker compose`).

## Últimos avances

1. `2026-12-09 15:28` — Vitest, pre-commit y CI con tres jobs → `bitacora/2026-12-09-1528-vitest-pre-commit-y-ci.md`
2. `2026-12-09 15:18` — Esqueleto frontend React con login simulado y estado de la API → `bitacora/2026-12-09-1518-esqueleto-frontend.md`
3. `2026-12-09 15:07` — Capa de datos con SQLAlchemy, Alembic y alcance obligatorio → `bitacora/2026-12-09-1507-capa-de-datos.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 5 | En curso: sigue F0.6 |
| 1 — Identidad y alcance | 10 | 0 | No iniciada |
| 2 — Catálogo PME y planes locales | 5 | 0 | No iniciada |
| 3 — Talleres e instrumentos | 4 | 0 | No iniciada |
| 4 — Ingesta DIA y comparativas | 4 | 0 | No iniciada |
| 5 — Alertas y convivencia | 5 | 0 | No iniciada |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**F0.6 — entorno ejecutable.** `docker compose up` debe levantar API + web + seed mínimo, con `.env.example` y un comando único de arranque.

**Bloqueo conocido:** Docker no está instalado en la máquina de desarrollo. Si sigue así, se documenta el `Dockerfile` y el `compose.yaml` sin poder ejecutarlos, y se avanza a F0.7 dejando F0.6 marcado como "no verificado".

## Decisiones pendientes

Pendientes de negocio; bloquean la Fase 5, no la Fase 0:

| ADR | Tema |
|---|---|
| ADR-005 | Alcance legal de la firma |
| ADR-008 | Datos sensibles de menores |

Aceptadas: ADR-001 (alcance por establecimiento), ADR-002 (año escolar), ADR-003 (UUIDv7), ADR-004 (JWT + refresh), ADR-006 (CLP entero), ADR-007 (almacenamiento local/S3), ADR-009 (SQLAlchemy agnóstico) y ADR-010 (**SQLite como motor definitivo**).

## Cómo levantarlo

```powershell
.\.venv\Scripts\python.exe -m uvicorn prismapme.main:app --reload --port 8000
```

```powershell
cd frontend
npm run dev
```

En VS Code: `F5` → **Todo: API + Frontend**. Login: cualquier correo válido y la clave `demo`.

## Verificación

Todo junto:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
cd frontend; npm run test; npm run build; cd ..
python scripts/verificar_proyecto.py
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

Estado esperado: 26 pruebas backend, 12 frontend, sin hallazgos de Ruff ni mypy, verificador `OK` y hooks en `Passed`.

## Bloqueos

- **Docker no instalado**: F0.6 no se puede verificar en esta máquina.
- La prueba de carga de escritura (ADR-010) sigue pendiente antes de F1.6.
- No hay umbral de cobertura acordado; se decide al iniciar F1.1.

## Última actualización

`2026-12-09 15:28` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
