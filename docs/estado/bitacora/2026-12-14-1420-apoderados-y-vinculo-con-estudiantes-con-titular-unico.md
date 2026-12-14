---
fecha: 2026-12-14 14:20
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 2
slice: T2.0.3
tipo: feature
resumen: Apoderados y vinculo con estudiantes con titular unico
---

# Apoderados y vínculo con estudiantes con titular único

## Objetivo

Cerrar T2.0: que el establecimiento gestione apoderados con RUN validado y los vincule a estudiantes indicando parentesco y titularidad, sin duplicados y sin cruzar establecimientos.

## Qué se hizo

- Tablas `apoderado` y `estudiante_apoderado` (migración `0010`):
  - Apoderado por establecimiento con RUN único, nombres, apellidos, correo y teléfono opcionales.
  - Vínculo N:M estudiante-apoderado con año (derivado del estudiante), `parentesco` y `es_titular`; único por par estudiante-apoderado.
  - FK `CASCADE` desde estudiante (borrarlo arrastra sus vínculos) y `RESTRICT` desde apoderado (con vínculos no se borra).
- Dominio: normalización de parentesco y teléfono; correo opcional validado con la política existente.
- Casos de uso: CRUD de apoderados (con búsqueda por RUN, nombres o apellidos), vincular, listar vínculos y desvincular; vínculos y apoderados siempre acotados al establecimiento.
- **Titular único por estudiante**: marcar uno como titular quita la titularidad de los demás en la misma transacción.
- API `GET/POST/PATCH/DELETE /api/establecimientos/{id}/apoderados` y `GET/POST/DELETE /api/establecimientos/{id}/estudiantes/{estudiante_id}/apoderados`, con `academico.leer` / `academico.editar` y auditoría `apoderado.*` / `vinculo.*`.
- Pantalla `/apoderados`: alta/edición/eliminación de apoderados y gestión de vínculos por estudiante (año → estudiante → apoderados vinculados, titular y desvincular). Entrada nueva en el menú.
- **9 pruebas nuevas de backend** (238 en total) y **3 de frontend** (43 en total). La matriz RBAC incluye el listado de apoderados.

## Archivos

- `src/prismapme/domain/academico/__init__.py` — parentesco y teléfono.
- `src/prismapme/infrastructure/db/models/academico.py`, `migrations/versions/0010_apoderados.py`.
- `src/prismapme/application/academico.py` — apoderados y vínculos.
- `src/prismapme/interfaces/api/routes/academico.py`.
- `frontend/src/features/academico/{api.ts,PaginaApoderados.tsx,PaginaApoderados.test.tsx}`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx}`.
- `tests/test_apoderados_api.py`, `tests/test_matriz_rbac.py`.
- Plan, backlog y estado.

## Decisiones

- **Apoderado sin año escolar**: es un dato maestro del establecimiento y sobrevive a los años; el vínculo guarda el año del estudiante para cumplir ADR-002 y facilitar consultas por año.
- **Un vínculo por par estudiante-apoderado**: la restricción única evita duplicados; el parentesco se actualiza desvinculando y volviendo a vincular (siguiente mejora: editar el vínculo).
- **Titular único**: en vez de rechazar el segundo titular, se degrada el anterior; es lo que espera quien cambia de apoderado titular.
- **Borrar estudiante arrastra el vínculo, borrar apoderado no**: el vínculo depende del estudiante; un apoderado puede tener otros estudiantes y no se elimina mientras esté vinculado (409 legible).
- **Búsqueda con `ILIKE`**: suficiente para el volumen de un establecimiento.

## Pendientes

- **T2.0 queda cerrada**. Siguiente: **T2.1** (catálogo de los 34 estándares con trazabilidad a la fuente oficial).
- Conectar la validación del RUN de F1.6 contra la nómina del curso (los datos ya existen; falta la regla en el flujo de firma).
- Editar parentesco/titular de un vínculo sin desvincular (hoy se elimina y crea de nuevo).
- Sigue abierto ADR-008 para datos personales de menores y apoderados.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 238 passed · cobertura 92.18%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 64 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
cd frontend; npm run test:coverage             # 43 passed · 85.64/76.2/84.29/85.43
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba manual: crear apoderado con RUN con puntos (normalizado); repetir RUN (409); vincular como titular y luego otro titular (el primero queda no titular); intentar borrar apoderado vinculado (409); desvincular y borrar (204); cerrar el año e intentar vincular (409).

## Siguiente paso

T2.1 — cargar el catálogo de los 34 estándares indicativos (4 dimensiones, 12 subdimensiones) con trazabilidad a la fuente oficial y validación funcional.
