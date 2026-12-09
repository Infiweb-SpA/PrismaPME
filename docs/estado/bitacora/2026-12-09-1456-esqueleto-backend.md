---
fecha: 2026-12-09 14:56
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 0
slice: F0.2
tipo: feature
resumen: Esqueleto backend FastAPI con convencion de errores y pruebas
---

# Esqueleto backend FastAPI con convención de errores y pruebas

## Objetivo

Ejecutar F0.2: dejar un backend ejecutable y verificable antes de tocar base de datos o frontend. El slice define la forma que tendrán todos los endpoints futuros: configuración por entorno, logging estructurado, errores uniformes y endpoints de salud.

## Qué se hizo

- Proyecto instalable con `pyproject.toml` y layout `src/`, organizado en las cuatro capas de la arquitectura (`domain`, `application`, `infrastructure`, `interfaces`).
- Configuración con `pydantic-settings`, prefijo `PRISMAPME_`, archivo `.env` y `.env.example` versionado.
- Logging estructurado con formato `text` para desarrollo y `json` para servidor.
- Contrato de errores único en formato Problem Details (RFC 9457): 404, 405, 422 con detalle de campos, y 500 que nunca filtra el mensaje ni la traza.
- Middleware `RequestContextMiddleware`: genera o respeta `X-Request-ID`, lo devuelve en la respuesta y lo deja en el log de acceso.
- Endpoints `GET /health` y `GET /version` en la raíz, fuera del prefijo de negocio `/api`.
- App factory `create_app()` para que las pruebas creen instancias aisladas.
- 10 pruebas: salud, versión, identificador de petición y las cuatro variantes de error.
- Aprobados ADR-001, 002, 003, 004, 006, 007 y 009; quedan en `Propuesta` ADR-005, ADR-008 y ADR-010 por requerir criterio de negocio.

## Archivos

- `pyproject.toml`, `.env.example` — proyecto y configuración.
- `src/prismapme/config.py`, `logging_config.py` — configuración y logging.
- `src/prismapme/main.py` — app factory.
- `src/prismapme/interfaces/api/problems.py` — Problem Details y handlers.
- `src/prismapme/interfaces/api/middleware.py` — identificador de petición.
- `src/prismapme/interfaces/api/router.py`, `routes/system.py` — routers.
- `src/prismapme/{domain,application,infrastructure}/__init__.py` — capas vacías documentadas.
- `tests/conftest.py`, `tests/test_system.py`, `tests/test_errors.py` — 10 pruebas.
- `docs/adr/` — 7 ADR pasan a `Aceptada`.
- `README.md`, `AGENTS.md` — comandos de desarrollo local.
- `docs/plan desarrollo/` — F0.1 y F0.2 marcados, tabla de control actualizada.

## Decisiones

- El módulo de errores vive en `interfaces/api/problems.py`, no en la raíz: Problem Details es una preocupación HTTP y el dominio no debe conocerla.
- `X-Request-ID` se agrega también en la respuesta de error 500, porque el handler de excepción corre fuera del middleware y de otro modo la cabecera se perdía.
- `/health` y `/version` quedan fuera de `/api` para que el monitoreo no dependa del prefijo de negocio.
- La documentación interactiva (`/docs`) se expone solo con `PRISMAPME_DEBUG=true`.
- Se renuncia a verificar arranque en contenedor en este slice: Docker no está instalado. Queda para F0.6.

## Pendientes

- F0.3: capa de datos (SQLAlchemy, Alembic, pragmas, Unit of Work).
- F0.6: verificar `docker compose up` cuando haya Docker disponible.
- ADR-005, ADR-008, ADR-010 siguen en `Propuesta`.
- El TestClient emite un aviso de deprecación sobre `httpx`; se resolverá cuando se adopte `httpx2` (no bloquea).

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
```

Resultado: 10 pruebas en verde, Ruff sin hallazgos, mypy sin errores en 14 archivos.
Además se levantó `uvicorn prismapme.main:app` y se comprobó en vivo: `/health` y `/version` responden 200, una ruta inexistente responde 404.

## Siguiente paso

F0.3 — capa de datos: SQLAlchemy 2.0, Alembic baseline, pragmas `journal_mode=WAL` y `foreign_keys=ON`, Unit of Work y repositorio base con alcance por establecimiento y año escolar.
