---
fecha: 2026-12-14 15:39
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 3
slice: T3.2
tipo: feature
resumen: Instrumentos versionados con criterios y niveles inmutables fuera de borrador
---

# Instrumentos versionados: checklists y rúbricas inmutables fuera de borrador

## Objetivo

Ejecutar T3.2: construir checklists cuantificables y rúbricas por taller o salida, con criterios, niveles y versionado del instrumento; cada versión nace en `BORRADOR` y deja de editarse al salir de ese estado.

## Qué se hizo

- Dominio `talleres/instrumentos.py`: `TipoInstrumento` (`CHECKLIST`/`RUBRICA`), `EstadoVersion` (`BORRADOR`, `EN_REVISION`, `OBSERVADO`, `VALIDADO`) y validación de definiciones (al menos un criterio, nombres únicos, puntajes coherentes, rúbrica con al menos 2 niveles por criterio).
- Tablas `instrumento`, `instrumento_version`, `criterio_instrumento` y `nivel_criterio` (migración `0016`), con establecimiento y año en todas.
- Casos de uso: crear instrumento (nace con versión 1 en `BORRADOR`), listar por taller, actualizar nombre/descripción, eliminar (solo si todas las versiones están en `BORRADOR`), crear nueva versión **copiando** los criterios y niveles de la última, y definir la versión (reemplaza criterios y niveles; **409 si la versión no está en `BORRADOR`**).
- API bajo `/api/establecimientos/{id}`: instrumentos por taller, versiones, definición (`PUT`) y detalle; permisos `talleres.leer`/`talleres.editar` y auditoría `instrumento.*` / `instrumento.version.*`.
- Pantalla `/instrumentos` («Instrumentos»): selección de año y taller, alta de instrumento, versiones con estado, editor de criterios y niveles (para rúbricas) y modo solo lectura cuando la versión no es `BORRADOR` o el año está cerrado.
- **9 pruebas nuevas de backend** (288 en total) y **2 de frontend** (56 en total).

## Archivos

- `src/prismapme/domain/talleres/instrumentos.py`.
- `src/prismapme/infrastructure/db/models/talleres.py`, `migrations/versions/0016_instrumentos.py`.
- `src/prismapme/application/instrumentos.py`.
- `src/prismapme/interfaces/api/routes/instrumentos.py`, `router.py`.
- `frontend/src/features/talleres/{api.ts,PaginaInstrumentos.tsx,PaginaInstrumentos.test.tsx}`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx}`.
- `tests/test_instrumentos_api.py`.
- Plan, backlog y estado.

## Decisiones

- **Edición por reemplazo de definición (`PUT`)**: el constructor envía todos los criterios y niveles y el dominio valida todo junto; evita estados intermedios inválidos entre llamadas.
- **Nueva versión copia la anterior**: es el caso real de corregir un instrumento sin perder la versión previa.
- **Inmutabilidad por estado**: fuera de `BORRADOR` no se edita la versión ni se elimina el instrumento. T3.3 agregará las transiciones y la trazabilidad de quién valida.
- **Estados ya modelados**: `EN_REVISION`, `OBSERVADO` y `VALIDADO` existen en el enum para que T3.3 no migre datos; hoy solo `BORRADOR` es alcanzable por API.
- **Niveles solo en rúbricas**: el checklist usa criterios con puntaje; la rúbrica exige al menos dos niveles por criterio con puntaje entre 0 y el máximo.

## Pendientes

- **T3.3**: flujo de validación UTP con transiciones, quién valida y auditoría.
- **T3.4**: asistencia QR y evaluación por criterios con cálculo de `% de logro` y bloqueo por "versión usada".
- La UI no edita descripción de criterios ni de niveles (la API sí los guarda y los tests cubren su validación).
- `PATCH` de instrumento no permite vaciar la descripción.
- Siguen abiertos el Manual de Buenas Prácticas Docentes, ADR-005 y ADR-008.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 288 passed · cobertura 92.36%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 81 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
cd frontend; npm run test:coverage             # 56 passed · 83.58/75.97/80.66/83.22
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba manual: crear checklist y rúbrica (v1 `BORRADOR`); definir criterios; en rúbrica intentar un solo nivel (422); crear v2 (copia criterios); editar v2 sin tocar v1; simular estado `EN_REVISION` y comprobar 409 al editar; cerrar el año y comprobar 409 en escrituras.

## Siguiente paso

T3.3 — flujo de validación UTP: `BORRADOR → EN_REVISION → OBSERVADO / VALIDADO` con trazabilidad de quién validó.
