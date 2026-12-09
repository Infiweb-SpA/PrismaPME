# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 0 en curso: backend, base de datos y frontend funcionando de punta a punta. Falta la capa de calidad y CI (F0.5).

## Fase actual

**Fase 0 — Fundaciones técnicas.** Último slice cerrado: **F0.4** (esqueleto frontend).
Siguiente slice: **F0.5** (vitest, pre-commit y CI).

## Últimos avances

1. `2026-12-09 15:18` — Esqueleto frontend React con login simulado y estado de la API → `bitacora/2026-12-09-1518-esqueleto-frontend.md`
2. `2026-12-09 15:07` — Capa de datos con SQLAlchemy, Alembic y alcance obligatorio → `bitacora/2026-12-09-1507-capa-de-datos.md`
3. `2026-12-09 14:56` — Esqueleto backend FastAPI con convención de errores y pruebas → `bitacora/2026-12-09-1456-esqueleto-backend.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 4 | En curso: sigue F0.5 |
| 1 — Identidad y alcance | 10 | 0 | No iniciada |
| 2 — Catálogo PME y planes locales | 5 | 0 | No iniciada |
| 3 — Talleres e instrumentos | 4 | 0 | No iniciada |
| 4 — Ingesta DIA y comparativas | 4 | 0 | No iniciada |
| 5 — Alertas y convivencia | 5 | 0 | No iniciada |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**F0.5 — calidad y CI.** Vitest para el frontend, pre-commit y pipeline `lint + test + build`.

Al terminarlo se debe poder: romper una regla de estilo o un test y ver que el pipeline falla antes del merge.

## Cómo levantarlo

Backend (puerto 8000) y frontend (puerto 5173) van en paralelo:

```powershell
.\.venv\Scripts\python.exe -m uvicorn prismapme.main:app --reload --port 8000
```

```powershell
cd frontend
npm install
npm run dev
```

En VS Code: `F5` → **Todo: API + Frontend**. Login de demostración: cualquier correo válido y la clave `demo`.

## Arquitectura vigente

| Capa | Ubicación | Regla |
|---|---|---|
| Interfaz HTTP | `src/prismapme/interfaces/api/` | Errores siempre en Problem Details; `X-Request-ID` en toda respuesta |
| Aplicación | `src/prismapme/application/` | Vacía: primer caso de uso en F1.1 |
| Dominio | `src/prismapme/domain/` | Vacío: entidades en F1.1 |
| Infraestructura | `src/prismapme/infrastructure/db/` | Ningún repositorio con `establecimiento_id` se construye sin `Alcance` |
| Frontend | `frontend/src/` | Rutas relativas; el proxy de Vite apunta a FastAPI |

## Decisiones pendientes

| ADR | Tema | Requiere |
|---|---|---|
| ADR-005 | Firma como evidencia interna | **Negocio** |
| ADR-008 | Datos sensibles de menores | **Negocio y legal** |
| ADR-010 | Escritores concurrentes esperados | **Negocio** |

Aceptadas: ADR-001, 002, 003, 004, 006, 007 y 009.

## Bloqueos

- **F0.6** (docker compose) no se puede verificar: Docker no está instalado en la máquina de desarrollo.
- ADR-010 debe resolverse antes de F1.1: decide si se queda en SQLite o se migra a Postgres antes del primer CRUD.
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

Backend:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
```

Frontend:

```powershell
cd frontend
npm run build
```

## Última actualización

`2026-12-09 15:18` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
