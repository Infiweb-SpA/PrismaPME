---
fecha: 2026-12-14 18:48
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 3
slice: T3.3
tipo: feature
resumen: Validacion UTP con transiciones y trazabilidad de quien valida
---

# Validación UTP con transiciones y trazabilidad de quién valida

## Objetivo

Ejecutar T3.3: implementar el flujo `BORRADOR → EN_REVISION → OBSERVADO / VALIDADO` de los instrumentos, con quién envía, quién revisa, cuándo y con qué observaciones.

## Qué se hizo

- Máquina de estados en `domain/talleres/instrumentos.py`: `TRANSICIONES` y `exigir_transicion`. Solo se permite `BORRADOR → EN_REVISION` y `EN_REVISION → OBSERVADO | VALIDADO`; una versión observada o validada es terminal y para corregir se crea una nueva versión.
- Migración `0017` (batch sobre SQLite): columnas `enviada_en`, `enviada_por_id`, `revisada_en`, `revisada_por_id` (FK a usuario con `SET NULL`) y `observaciones` en `instrumento_version`.
- Casos de uso `enviar_a_revision` (exige criterios definidos) y `revisar_version` (observar exige observaciones; validar las admite opcionales). El año cerrado bloquea ambas transiciones.
- API:
  - `POST .../versiones/{id}/enviar-revision` con `talleres.editar`.
  - `POST .../versiones/{id}/revisar` con `talleres.validar` y cuerpo `{resultado, observaciones?}`.
  - El detalle de la versión devuelve fechas, identificadores y **nombres** de quien envió y revisó, además de las observaciones.
  - Auditoría `instrumento.version.enviada_revision` y `instrumento.version.revisada`.
- Pantalla `/instrumentos`: botón **Enviar a revisión** en versiones `BORRADOR`; panel de revisión en `EN_REVISION` con observaciones y botones **Validar** / **Observar**; trazabilidad visible de quién envió/revisó y las observaciones.
- **7 pruebas nuevas de backend** (295 en total) y **1 de frontend** (57 en total).

## Archivos

- `src/prismapme/domain/talleres/instrumentos.py` — transiciones y normalización de observaciones.
- `src/prismapme/infrastructure/db/models/talleres.py`, `migrations/versions/0017_validacion_utp.py`.
- `src/prismapme/application/instrumentos.py` — envío y revisión.
- `src/prismapme/interfaces/api/routes/instrumentos.py`.
- `frontend/src/features/talleres/{api.ts,PaginaInstrumentos.tsx,PaginaInstrumentos.test.tsx}`.
- `tests/test_validacion_utp_api.py`.
- Plan, backlog y estado.

## Decisiones

- **Máquina de estados explícita en dominio**: las rutas no deciden transiciones; cualquier caso de uso futuro usa la misma regla.
- **OBSERVADO es terminal**: la versión no se edita ni se reenvía; se crea una nueva versión en `BORRADOR` (que hereda los criterios) y se envía esa. Mantiene la inmutabilidad de lo revisado.
- **Permisos separados**: enviar exige `talleres.editar` (DOCENTE/SOSTENEDOR); revisar exige `talleres.validar` (UTP/SOSTENEDOR). DIRECTOR solo lee.
- **Observaciones obligatorias al observar**: un estado observado sin motivo no es accionable. Al validar son opcionales.
- **Nombres de usuarios resueltos al leer**: se guardan ids (para trazabilidad estable) y la API devuelve el nombre actual para mostrar en pantalla.

## Pendientes

- **T3.4**: asistencia con check-in QR y evaluación por habilidades con `% de logro`; una versión usada en una evaluación deberá quedar protegida también por esa razón.
- La pantalla muestra los botones de revisión a cualquier usuario; el backend rechaza con 403 si no tiene `talleres.validar` (el frontend aún no oculta por permiso).
- Las transiciones `OBSERVADO → EN_REVISION` no existen por diseño; si negocio prefiere reutilizar la versión observada tras corregir, se agrega con un ADR/slice.
- Siguen abiertos el Manual de Buenas Prácticas Docentes, ADR-005 y ADR-008.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 295 passed · cobertura 92.38%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 81 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
cd frontend; npm run test:coverage             # 57 passed · 83.37/76.21/80.26/83.01
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba manual: definir checklist; docente envía a revisión; UTP valida; en otra versión UTP observa con observaciones y comprueba que no se puede editar (409) ni volver a revisar, pero sí crear v2 en BORRADOR.

## Siguiente paso

T3.4 — registro de asistencia con check-in QR y evaluación por habilidades con cálculo automático de `% de logro`.
