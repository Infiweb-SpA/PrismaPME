---
fecha: 2026-12-14 19:41
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 4
slice: T4.1
tipo: feature
resumen: Importador CSV/XLSX de Appoderado con plantillas y previsualizacion
---

# Importador CSV/XLSX de Appoderado con plantillas y previsualización

## Objetivo

Arrancar la Fase 4 con **T4.1**: cargar archivos CSV/XLSX de Appoderado con mapeo flexible de columnas, plantillas reutilizables por establecimiento y previsualización con validación por fila antes de guardar.

## Qué se hizo

- **Lectura de archivos** (`infrastructure/ingesta/archivos.py`): detecta delimitador `;` o `,` en CSV (UTF-8/latin-1), lee XLSX con `openpyxl`, limpia cabeceras, rechaza columnas vacías o repetidas, y limita tamaño (5 MB) y filas (5000).
- **Dominio** (`domain/ingesta/appoderado.py`): mapeo `campo_destino -> columna_origen` con destinos `run`, `periodo`, `asignatura`, `nota`, `asistencia`, `anotacion`; exige RUN y al menos un campo de contenido; valida nota 1..7, asistencia 0..100 y largos de texto.
- **Modelos y migración `0019_ingesta_appoderado`**: `plantilla_importacion` (única por establecimiento y nombre), `ingesta_appoderado` (cabecera con archivo, mapeo y contadores) y `registro_academico` (nota/asistencia/anotación por estudiante). Todas con `establecimiento_id`; las transaccionales con `anio_escolar_id`.
- **Casos de uso** (`application/ingesta.py`): CRUD de plantillas, detección de columnas, previsualización sin persistir (vincula RUN normalizado a estudiante del año y reporta errores por fila) y confirmación transaccional que solo guarda si no hay filas inválidas y el año está editable.
- **API** (`routes/ingesta.py`): plantillas, `/importaciones/columnas`, `/importaciones/previsualizar`, `/importaciones`, `/ingestas` y `/registros-academicos`, con permisos `academico.importar`/`academico.leer` y auditoría `plantilla_importacion.*` e `ingesta.creada`.
- **Frontend** `/importaciones`: año, subida de archivo, columnas detectadas, mapeo guiado con plantillas reutilizables, previsualización con errores y confirmación deshabilitada si hay filas inválidas, más historial de importaciones.
- Dependencias nuevas: `openpyxl` y `python-multipart` en `pyproject.toml`.
- **10 pruebas backend nuevas (314 en total)** y **2 frontend (61 en total)**.

## Archivos

- `pyproject.toml` — dependencias y override de mypy para openpyxl.
- `src/prismapme/infrastructure/ingesta/archivos.py` — lector CSV/XLSX.
- `src/prismapme/domain/ingesta/appoderado.py` — reglas de mapeo y validación.
- `src/prismapme/infrastructure/db/models/ingesta.py` y `models/__init__.py`.
- `migrations/versions/0019_ingesta_appoderado.py`.
- `src/prismapme/application/ingesta.py`.
- `src/prismapme/interfaces/api/routes/ingesta.py` y `router.py`.
- `frontend/src/features/ingesta/{api.ts,PaginaImportaciones.tsx,PaginaImportaciones.test.tsx}`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx}`.
- `tests/test_importador_api.py`.
- Plan, backlog y estado.

## Decisiones

- **Vínculo por RUN normalizado** contra la nómina del año: filas con RUN inválido o de estudiante inexistente quedan como error de previsualización, no se importan a ciegas.
- **Confirmar es todo o nada**: si hay al menos una fila inválida se rechaza con 422 y no se crea ni cabecera ni registros. Previsualizar nunca escribe.
- **Plantillas por establecimiento**: guardan el mapeo como JSON y evitan repetir la configuración entre cargas; los nombres son únicos por establecimiento.
- **Mapeo flexible y explícito**: el usuario elige las columnas origen; no se adivinan encabezados salvo preseleccionar `RUN` si existe. Se exige RUN y al menos una columna de contenido.
- **Límites defensivos** (5 MB, 5000 filas) y rechazo de extensiones distintas de `.csv`/`.xlsx` para no cargar archivos arbitrarios en memoria.
- **Año cerrado** bloquea confirmar pero permite previsualizar.

## Pendientes

- **Siguiente: T4.2** — gestión de los 3 hitos DIA (inicial, intermedio, final) por estudiante y por curso.
- No existe edición ni borrado de importaciones ni de registros académicos; si negocio lo pide, va en otro slice.
- La detección de columnas usa solo la primera hoja del XLSX y no admite elegir hoja.
- Las celdas con fechas se devuelven en ISO, pero el mapeo T4.1 aún no tiene campo de fecha.
- Siguen abiertos F0.6 (Docker), ADR-005, ADR-008 y el Manual de Buenas Prácticas Docentes.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 314 passed · cobertura 91.93%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 91 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head   # aplicada 0019
.\.venv\Scripts\python.exe -m alembic check      # Sin operaciones nuevas
.\.venv\Scripts\python.exe -m alembic downgrade 0018_evaluaciones; alembic upgrade head
cd frontend; npm run test:coverage             # 61 passed · 81.96/76.03/78.29/81.79
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba manual: subir un CSV de notas (columnas RUN, Ramo, Nota), mapear, previsualizar y confirmar; verificar que una fila con nota fuera de 1..7 impide confirmar; guardar el mapeo como plantilla y reutilizarlo; cargar el mismo formato en XLSX.

## Siguiente paso

**T4.2** — hitos anuales DIA (inicial, intermedio, final) por estudiante y por curso.
