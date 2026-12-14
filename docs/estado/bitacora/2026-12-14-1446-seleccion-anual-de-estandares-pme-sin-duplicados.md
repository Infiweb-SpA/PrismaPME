---
fecha: 2026-12-14 14:46
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 2
slice: T2.2
tipo: feature
resumen: Seleccion anual de estandares PME sin duplicados
---

# Selección anual de estándares PME sin duplicados

## Objetivo

Ejecutar T2.2: que cada establecimiento elija, para un año escolar, los estándares del catálogo oficial que priorizará en su PME, sin duplicados, con año editable y aislamiento entre establecimientos.

## Qué se hizo

- Tablas `pme_anual` (uno por establecimiento y año) y `pme_estandar_seleccionado` (migración `0012`), con unicidad por par PME-estándar y FKs `RESTRICT` a año y catálogo.
- Casos de uso en `application/pme.py`: seleccionar, listar y retirar. El contenedor `pme_anual` se crea al seleccionar el primer estándar; un año cerrado bloquea escrituras pero permite lectura.
- API bajo `/api/establecimientos/{id}/pme`:
  - `GET /pme?anio_escolar_id=…` con `pme.leer`.
  - `POST /pme/estandares` con `pme.editar` (409 si ya está seleccionado; 404 si el código o el año no existen).
  - `DELETE /pme/estandares/{codigo}?anio_escolar_id=…` con `pme.editar`.
  - Auditoría `pme.estandar.seleccionado` y `pme.estandar.retirado` con establecimiento y año.
- Pantalla `/pme` ampliada: selector de año, resumen de seleccionados, lista para retirar y botón **Seleccionar/Retirar** en cada fila del catálogo; un año cerrado queda en solo lectura.
- **7 pruebas nuevas de backend** (254 en total) y **1 de frontend** (46 en total). La matriz RBAC incluye la lectura de la selección.

## Archivos

- `src/prismapme/infrastructure/db/models/pme.py`, `migrations/versions/0012_seleccion_pme.py`.
- `src/prismapme/application/pme.py` — selección anual.
- `src/prismapme/interfaces/api/routes/pme_seleccion.py`, `router.py`.
- `frontend/src/features/pme/{api.ts,PaginaEstandares.tsx,PaginaEstandares.test.tsx}`.
- `tests/test_pme_seleccion_api.py`, `tests/test_matriz_rbac.py`.
- Plan, backlog y estado.

## Decisiones

- **`pme_anual` perezoso**: se crea al seleccionar el primer estándar; no hay endpoint de alta vacía que deje registros huérfanos. `GET` devuelve `pme_anual_id: null` mientras no haya selección.
- **Unicidad en base y en aplicación**: la restricción única es la red de seguridad; la comprobación previa devuelve 409 legible.
- **Sin campo de prioridad en este slice**: el catálogo oficial no trae indicadores ponderados y el plan pide la selección; el orden se resuelve cuando T2.3 defina metas y acciones. Los estándares seleccionados se listan por dimensión, subdimensión y código.
- **Los datos de selección llevan establecimiento y año**: cumplen ADR-001/002 y permiten consultas aisladas por establecimiento.
- **Año cerrado = solo lectura**: coherente con cursos, estudiantes y apoderados.

## Pendientes

- **T2.3**: acciones PME con metas, responsables, plazos, presupuesto y requisito de evidencia.
- **T2.4**: planes locales, reuniones, acuerdos y firma de asistencia reutilizando F1.6.2.
- No hay indicadores priorizados con peso todavía; si negocio lo pide, se agrega en T2.3 o un slice nuevo.
- Sigue abierto el Manual de Buenas Prácticas Docentes (fuente distinta) y ADR-005/ADR-008.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 254 passed · cobertura 92.41%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 70 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
cd frontend; npm run test:coverage             # 46 passed · 86.08/76.25/85.42/85.86
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba manual del flujo: crear establecimiento y año activo; selección vacía (`total: 0`); seleccionar 8.2 y 1.1; listar ordenados por dimensión y código; repetir uno (409); retirar (204); cerrar el año y comprobar que seleccionar o retirar devuelve 409 mientras la lectura sigue funcionando.

## Siguiente paso

T2.3 — CRUD de acciones PME con metas, responsables, plazos, presupuesto y requisito de evidencia (sin adjuntos todavía).
