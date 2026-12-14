---
fecha: 2026-12-14 15:18
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 2
slice: T2.4
tipo: feature
resumen: Planes locales, reuniones, acuerdos y asistencia por QR
---

# Planes locales, reuniones, acuerdos y asistencia por QR

## Objetivo

Ejecutar T2.4 y cerrar la Fase 2: planes locales por año, reuniones de gestión con acuerdos y asistencia firmada por QR reutilizando los accesos públicos (F1.6) y la evidencia de firma (F1.7).

## Qué se hizo

- Tablas `plan_local`, `reunion_gestion` y `acuerdo_reunion` (migración `0014`). La reunión guarda `sesion_publica_id` (única, FK `SET NULL`) cuando se le genera enlace de asistencia.
- Casos de uso en `application/planes.py`:
  - CRUD de planes locales por año (nombre único dentro del año, año editable).
  - CRUD de reuniones por plan; borrar un plan con reuniones devuelve **409**.
  - Acuerdos por reunión (texto, responsable y fecha de compromiso opcionales); borrar una reunión con acuerdos o con asistencias firmadas devuelve **409**.
  - `crear_acceso_reunion`: crea una `SesionPublica` de tipo `REUNION` llamando a `accesos.crear` y la enlaza a la reunión. **Un enlace por reunión**; el token se muestra una sola vez.
- API bajo `/api/establecimientos/{id}`: `planes-locales`, `planes-locales/{id}/reuniones`, `reuniones/{id}`, `reuniones/{id}/acceso`, `reuniones/{id}/acuerdos` y borrado de acuerdos, con `pme.leer` / `pme.editar` y auditoría `plan_local.*`, `reunion.*`, `acuerdo.*`.
- La firma de asistencia reutiliza íntegramente `/api/publico/{token}/registros` y la evidencia SHA-256: cada firmante recibe su comprobante verificable.
- Pantalla `/planes` («Planes locales»): año, planes, reuniones, generación de enlace con QR y enlace copiable, acuerdos y tabla de asistencia firmada.
- **8 pruebas nuevas de backend** (272 en total) y **2 de frontend** (51 en total). La matriz RBAC incluye los planes locales.

## Archivos

- `src/prismapme/infrastructure/db/models/pme.py`, `migrations/versions/0014_planes_locales.py`.
- `src/prismapme/application/planes.py`.
- `src/prismapme/interfaces/api/routes/planes.py`, `router.py`.
- `frontend/src/features/pme/{api.ts,PaginaPlanes.tsx,PaginaPlanes.test.tsx}`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx}`.
- `tests/test_planes_locales_api.py`, `tests/test_matriz_rbac.py`.
- Plan, backlog y estado.

## Decisiones

- **Un enlace de asistencia por reunión**: evita perder trazabilidad de la evidencia si se regenera. Si se necesita otro QR, se crea otra reunión. El primero se puede cerrar desde `/accesos`.
- **Reutilizar F1.6/F1.7 sin duplicar tablas**: la asistencia a la reunión es una sesión pública de tipo `REUNION`; sus firmas y evidencias son las mismas que ya se auditan.
- **No borrar historia con firmas**: una reunión con asistencias firmadas no se elimina (la evidencia debe sobrevivir); tampoco una con acuerdos o un plan con reuniones.
- **Acuerdos con responsable y compromiso opcionales**: permiten registrar decisiones simples sin obligar a asignar a una persona.

## Pendientes

- **Fase 2 cerrada** (T2.0-T2.4). Siguiente: **Fase 3** — detallar y arrancar por T3.1 (talleres y salidas vinculados a acciones PME).
- Editar o cerrar reuniones y planes desde la UI (hoy se crea/elimina; el `PATCH` existe en la API).
- Exportar acta de reunión con acuerdos y firmantes queda para la Fase 6 (expediente).
- La UI de planes no permite reabrir el enlace una vez perdido (por diseño el token no se recupera).
- Siguen abiertos el Manual de Buenas Prácticas Docentes, ADR-005 y ADR-008.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 272 passed · cobertura 92.16%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 74 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
cd frontend; npm run test:coverage             # 51 passed · 85.16/75.72/83.54/84.85
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba manual del flujo completo: crear plan y reunión; generar enlace QR (tipo `REUNION`, vencimiento configurable); firmar como apoderado con `/api/publico/{token}/registros`; comprobar evidencia íntegra en `/api/publico/evidencias/{id}`; registrar acuerdo; intentar borrar la reunión (409); cerrar el enlace desde `/accesos`; un segundo intento de enlace también da 409.

## Siguiente paso

Fase 3 — Talleres, instrumentos y validación UTP: detallar sus slices y comenzar por T3.1 (talleres y salidas pedagógicas vinculados a acciones PME).
