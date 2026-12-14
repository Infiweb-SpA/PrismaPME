---
fecha: 2026-12-14 14:08
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 2
slice: T2.0.2
tipo: feature
resumen: Estudiantes por anio y curso con RUN validado
---

# Estudiantes por año y curso con RUN validado

## Objetivo

Ejecutar T2.0.2: que el establecimiento registre la nómina de estudiantes por año y curso, con RUN validado por módulo 11, único dentro del año, y que un curso con estudiantes no se pueda borrar por accidente.

## Qué se hizo

- Tabla `estudiante` (migración `0009`): establecimiento, año, curso, RUN, nombres y apellidos. RUN único dentro del año y FK `RESTRICT` al curso.
- Validación de RUN con el módulo 11 existente y normalización a formato `12345678-5`; el nombre y apellidos se normalizan y limitan.
- Casos de uso: crear, listar (por año y curso), actualizar (incluido cambio de curso o RUN) y eliminar. El curso debe pertenecer al **mismo establecimiento y año**.
- **Protección del borrado de cursos**: `DELETE /cursos/{id}` devuelve **409** con mensaje legible si el curso tiene estudiantes.
- API `GET/POST/PATCH/DELETE /api/establecimientos/{id}/estudiantes` con `academico.leer` y `academico.editar`; auditoría `estudiante.*` sin exponer el RUN en el detalle.
- Pantalla `/estudiantes`: selector de año y curso, alta con RUN, edición en línea (incluido cambio de curso), eliminación con confirmación y solo lectura en años cerrados. Entrada nueva en el menú.
- **10 pruebas nuevas de backend** (229 en total) y **3 de frontend** (40 en total); la matriz RBAC incluye el listado de estudiantes.

## Archivos

- `src/prismapme/domain/academico/__init__.py` — normalización de nombres.
- `src/prismapme/infrastructure/db/models/academico.py`, `migrations/versions/0009_estudiantes.py`.
- `src/prismapme/application/academico.py` — estudiantes y guardia de borrado de curso.
- `src/prismapme/interfaces/api/routes/academico.py`.
- `frontend/src/features/academico/{api.ts,PaginaEstudiantes.tsx,PaginaEstudiantes.test.tsx}`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx}`.
- `tests/test_estudiantes_api.py`, `tests/test_matriz_rbac.py`.
- Plan, backlog y estado.

## Decisiones

- **RUN único por año, no global**: un estudiante que repite año tiene una fila por año; el mismo RUN puede repetirse en otro año.
- **Curso del mismo año**: si el curso no existe en el establecimiento o pertenece a otro año, devuelve 404. Evita matrículas incoherentes.
- **Borrado de curso bloqueado en aplicación y en base**: la comprobación devuelve 409 claro y la FK `RESTRICT` es la red de seguridad.
- **El RUN no se guarda en el detalle de auditoría**: el identificador de la fila basta para trazar la operación sin duplicar dato personal en otra tabla.
- **Año cerrado bloquea toda escritura**: crear, editar, cambiar de curso y eliminar exigen año editable.

## Pendientes

- **T2.0.3**: apoderados y vínculo `estudiante_apoderado` con parentesco y titular.
- La validación del RUN de F1.6 contra la nómina del curso se puede conectar al cerrar T2.0.3.
- Un estudiante con país de origen distinto o casos sin RUN están fuera de este slice; queda anotado para ADR-008.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 229 passed · cobertura 92.26%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 64 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
cd frontend; npm run test:coverage             # 40 passed · 84.67/74.4/82.93/84.46
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba manual: crear establecimiento, año activo y curso; agregar estudiante con RUN con puntos (se guarda normalizado); repetir RUN (409); RUN con DV incorrecto (422); eliminar el curso con estudiantes (409); eliminar estudiante y luego el curso (204).

## Siguiente paso

T2.0.3 — apoderados y vínculo estudiante-apoderado con parentesco y titular.
