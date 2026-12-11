# PrismaPME

Sistema de gestión administrativa para PME (Plan de Mejoramiento Educativo) y acompañamiento escolar: ERP para establecimientos educacionales que articula gestión estratégica (PEI, Estándares Indicativos, PME y Planes Locales) con la operación diaria en aula, evaluación por hitos DIA, convivencia formativa, entrevistas con apoderados y trazabilidad documental.

## Estado

Fase 1 (identidad y alcance) en curso. Establecimientos y año escolar ya funcionan de punta a punta; la autenticación llega en F1.2.

El estado vigente siempre está en `docs/estado/ESTADO_ACTUAL.md`.

## Documentación

| Documento | Contenido |
|---|---|
| `AGENTS.md` | **Punto de entrada para cualquier agente**: qué leer, en qué orden y qué registrar al terminar |
| `docs/estado/ESTADO_ACTUAL.md` | Estado vigente del proyecto (leer primero) |
| `docs/estado/bitacora/` | Historial de avances, un archivo por avance |
| `docs/adr/` | Decisiones arquitectónicas, una por archivo |
| `docs/plan desarrollo/arquitectura_y_flujos_del_erp_escolar_pme.md` | Visión general, arquitectura, roles y flujos del sistema |
| `docs/plan desarrollo/backlog_y_lista_de_tareas_de_desarrollo_erp_pme.md` | Stack, modelo de datos y alcance funcional por fases |
| `docs/plan desarrollo/plan_de_ejecucion_y_hitos.md` | **Plan de ejecución**: slices, Definition of Done, dependencias y control de avance |
| `docs/diagramas/esquema.excalidraw` | Diagrama de capas del dominio |
| `docs/articles-207508_estandar.pdf` | Fuente oficial del catálogo de estándares indicativos |

## Stack

- **Backend:** FastAPI con Clean Architecture (`domain/`, `application/`, `infrastructure/`, `interfaces/api/`).
- **Base de datos:** SQLite (WAL, claves foráneas activas, respaldos automatizados), abstraída vía SQLAlchemy.
- **Frontend:** React + TypeScript.
- **Despliegue:** on-premise (servicio local) y nube (VPS / contenedor) con la misma base de código.

## Cómo retomar el trabajo

Si eres una persona o un agente que llega nuevo, no leas el repositorio completo:

1. Lee `docs/estado/ESTADO_ACTUAL.md` (una página).
2. Lee tu slice en `docs/plan desarrollo/plan_de_ejecucion_y_hitos.md`.
3. Ejecuta `python scripts/verificar_proyecto.py`.
4. Al terminar, registra el avance con `python scripts/nuevo_avance.py --help`.

El protocolo completo está en `AGENTS.md`.

## Desarrollo local

Requiere Python 3.11 o superior. Docker no es necesario para trabajar en el backend.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn prismapme.main:app --reload --port 8000
```

- `GET /health` y `GET /version` responden sin autenticación.
- Pruebas: `.\.venv\Scripts\python.exe -m pytest`
- Lint y tipos: `.\.venv\Scripts\python.exe -m ruff check .` y `.\.venv\Scripts\python.exe -m mypy`
- Base de datos: `.\.venv\Scripts\python.exe -m alembic upgrade head`
- La documentación interactiva (`/docs`) solo se expone con `PRISMAPME_DEBUG=true`.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Abre http://127.0.0.1:5173. El servidor de Vite reenvía `/health`, `/version` y `/api` a FastAPI en el puerto 8000, así que la API debe estar corriendo en paralelo. Usuario de demostración: `director@liceo.cl` con la clave `demo1234` (lo crea el seed; si no existe, ejecuta `python -m prismapme.infrastructure.db.demo`).

- Build de producción: `npm run build`
- Verificación de tipos: `npm run typecheck`
- Pruebas: `npm run test`

### Antes de commitear

```powershell
.\.venv\Scripts\python.exe -m pre_commit install   # una sola vez
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

El pipeline de CI repite lo mismo en GitHub Actions (`.github/workflows/ci.yml`).
