---
fecha: 2026-12-14 19:27
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 3
slice: T3.4
tipo: feature
resumen: Asistencia QR por taller y evaluacion con porcentaje de logro
---

# Asistencia QR por taller y evaluación con porcentaje de logro

## Objetivo

Cerrar la Fase 3: registro de asistencia con check-in QR reutilizando F1.6/F1.7 y evaluación por habilidades sobre una versión validada del instrumento, con cálculo automático de `% de logro`.

## Qué se hizo

- **Asistencia QR por taller**: `taller.sesion_publica_id` (migración `0018`) y `POST /api/establecimientos/{id}/talleres/{taller_id}/acceso` que crea una `SesionPublica` tipo `SALIDA` (un enlace por taller, token mostrado una vez). La pantalla `/talleres` genera el enlace y muestra el QR. Borrar un taller con asistencias firmadas devuelve **409**.
- **Evaluaciones**:
  - Tablas `evaluacion` (única por taller y versión), `evaluacion_estudiante` (puntaje total, máximo y `porcentaje_logro`) y `resultado_criterio` (puntaje y nivel por criterio).
  - Dominio `talleres/evaluacion.py`: `calcular_porcentaje_logro` con validación de rango.
  - Casos de uso: crear evaluación solo con versión `VALIDADO`; evaluar a un estudiante validando que los resultados cubran exactamente los criterios de la versión (checklist: puntaje 0..máximo; rúbrica: nivel del criterio), que el estudiante sea del año y que no se evalúe dos veces al mismo estudiante.
  - API `POST/GET .../talleres/{id}/evaluaciones`, `GET .../evaluaciones/{id}` y `POST .../evaluaciones/{id}/estudiantes` con `talleres.editar` / `talleres.leer` y auditoría `evaluacion.*`.
  - Pantalla `/evaluaciones`: año, taller, instrumento validado, alta de evaluación, formulario dinámico según tipo (puntajes o niveles) y tabla de resultados con `% de logro`.
- **9 pruebas nuevas de backend** (304 en total) y **2 de frontend** (59 en total).

## Archivos

- `src/prismapme/domain/talleres/evaluacion.py`.
- `src/prismapme/infrastructure/db/models/talleres.py`, `migrations/versions/0018_evaluaciones.py`.
- `src/prismapme/application/{talleres,evaluaciones}.py`.
- `src/prismapme/interfaces/api/routes/{talleres,evaluaciones}.py`, `router.py`.
- `frontend/src/features/talleres/{api.ts,PaginaTalleres.tsx,PaginaEvaluaciones.tsx,PaginaEvaluaciones.test.tsx}`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx}`.
- `tests/test_evaluaciones_api.py`.
- Plan, backlog y estado.

## Decisiones

- **Reutilizar F1.6/F1.7 para la asistencia del taller**: el enlace es una sesión pública `SALIDA`; cada firma produce la misma evidencia SHA-256 y se consulta en `/accesos`. Un enlace por taller para no perder trazabilidad; si se pierde, se crea otro taller.
- **Solo se evalúa con versión `VALIDADO`**: una versión en borrador, en revisión u observada no puede usarse para evaluar.
- **Resultados completos por versión**: el estudiante debe tener resultado en todos los criterios y en ninguno ajeno; el checklist no admite niveles y la rúbrica exige un nivel del mismo criterio.
- **`% de logro` calculado en dominio** y guardado con el puntaje total/máximo para que el resultado no cambie si luego se crea otra versión.
- **Un estudiante se evalúa una vez por evaluación**: repetir devuelve 409; si se quiere re-evaluar, se crea otra versión validada o una nueva evaluación no es posible con la misma versión (restricción única por taller y versión).

## Pendientes

- **Fase 3 cerrada** (T3.1-T3.4). Siguiente: **Fase 4** — detallar slices y arrancar por T4.1 (importador Appoderado con mapeo flexible).
- No se puede editar ni eliminar una evaluación ya registrada (queda para un slice posterior si negocio lo pide).
- La UI de evaluaciones no muestra el detalle por criterio de cada estudiante ni permite exportar; el detalle completo está en base y API.
- La pantalla de talleres muestra el enlace una vez; los asistentes se consultan en `/accesos`.
- Siguen abiertos el Manual de Buenas Prácticas Docentes, ADR-005 y ADR-008.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 304 passed · cobertura 92.53%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 84 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
cd frontend; npm run test:coverage             # 59 passed · 82.71/76.47/79.31/82.44
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba manual: generar enlace de asistencia de un taller (tipo `SALIDA`), firmar desde `/api/publico/{token}`, verificar la evidencia; crear evaluación con versión validada; evaluar checklist (8/10 y 5/5 → 86.67%); evaluar rúbrica eligiendo nivel (2/3 → 66.67%); repetir estudiante (409); intentar con versión en borrador (409).

## Siguiente paso

Fase 4 — detallar sus slices y comenzar por T4.1 (importador CSV/XLSX de Appoderado con mapeo flexible y previsualización).
