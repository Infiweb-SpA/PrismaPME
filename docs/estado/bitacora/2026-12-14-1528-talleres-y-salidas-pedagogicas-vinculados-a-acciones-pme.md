---
fecha: 2026-12-14 15:28
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 3
slice: T3.1
tipo: feature
resumen: Talleres y salidas pedagogicas vinculados a acciones PME
---

# Talleres y salidas pedagógicas vinculados a acciones PME

## Objetivo

Iniciar la Fase 3 con T3.1: que docentes y sostenedores gestionen talleres y salidas pedagógicas por año, cada uno vinculado a una acción PME del mismo año.

## Qué se hizo

- Plan de la Fase 3 detallado: criterios de aceptación para T3.1 a T3.4 (talleres, instrumentos versionados, validación UTP y evaluación con `% de logro`).
- Dominio `talleres`: `TipoTaller` (`TALLER` / `SALIDA`).
- Tabla `taller` (migración `0015`): establecimiento, año, acción PME (FK `RESTRICT`), tipo, nombre, descripción, fechas de inicio y término, lugar y responsable.
- Casos de uso: crear, listar (filtros por tipo y acción), actualizar (incluido cambio de acción) y eliminar. La acción debe existir en el mismo establecimiento y año; fechas coherentes; año cerrado en solo lectura.
- API `/api/establecimientos/{id}/talleres` con `talleres.leer` y `talleres.editar` y auditoría `taller.creado/actualizado/eliminado`. La respuesta incluye el código del estándar de la acción vinculada.
- Pantalla `/talleres` («Talleres y salidas»): año, selección de tipo y acción PME, fechas, lugar y responsable; tabla con tipo, acción y plazos; edición en línea y eliminación; aviso cuando aún no hay acciones PME.
- **7 pruebas nuevas de backend** (279 en total) y **3 de frontend** (54 en total). La matriz RBAC incluye el listado de talleres.

## Archivos

- `src/prismapme/domain/talleres/__init__.py`.
- `src/prismapme/infrastructure/db/models/talleres.py`, `migrations/versions/0015_talleres.py`.
- `src/prismapme/application/talleres.py`.
- `src/prismapme/interfaces/api/routes/talleres.py`, `router.py`.
- `frontend/src/features/talleres/{api.ts,PaginaTalleres.tsx,PaginaTalleres.test.tsx}`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx}`.
- `tests/test_talleres_api.py`, `tests/test_matriz_rbac.py`.
- Plan, backlog y estado.

## Decisiones

- **Vínculo obligatorio a una acción PME**: un taller o salida sin acción no tiene sentido en el PME; la acción debe ser del mismo año y establecimiento (404 si no).
- **Un modelo con `tipo` en vez de dos tablas**: taller y salida comparten campos y ciclo; T3.4 los tratará igual para asistencia y evaluación.
- **Permisos ya existentes**: `talleres.editar` lo tienen DOCENTE y SOSTENEDOR (coherente con «el docente propone talleres»); UTP y DIRECTOR leen; UTP validará instrumentos en T3.3.
- **Lugar y responsable opcionales**: permiten registrar un taller sin lugar definido y completarlo después.

## Pendientes

- **T3.2**: constructor de checklists/rúbricas versionadas.
- **T3.3**: flujo de validación UTP.
- **T3.4**: asistencia con check-in QR y evaluación con `% de logro`.
- Borrar una acción PME con talleres asociados devolverá un error de base hasta que T3.2/T3.4 agreguen la guardia amigable (409); hoy la FK `RESTRICT` protege la integridad.
- `PATCH` no permite vaciar fechas ni textos opcionales (null = no cambiar), igual que en acciones.
- Siguen abiertos el Manual de Buenas Prácticas Docentes, ADR-005 y ADR-008.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 279 passed · cobertura 92.17%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 78 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
cd frontend; npm run test:coverage             # 54 passed · 85.05/75.83/83.56/84.68
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba manual: crear acción PME; crear taller y salida vinculados; filtrar por tipo; actualizar uno moviéndolo a otra acción; intentar con acción de otro año (404); cerrar el año y comprobar 409 en escrituras; eliminar taller (204).

## Siguiente paso

T3.2 — constructor de listas de cotejo y rúbricas con versionado del instrumento.
