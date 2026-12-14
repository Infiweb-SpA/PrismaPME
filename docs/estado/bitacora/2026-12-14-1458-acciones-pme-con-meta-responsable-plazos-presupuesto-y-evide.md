---
fecha: 2026-12-14 14:58
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 2
slice: T2.3
tipo: feature
resumen: Acciones PME con meta, responsable, plazos, presupuesto y evidencia
---

# Acciones PME con meta, responsable, plazos, presupuesto y evidencia

## Objetivo

Ejecutar T2.3: CRUD de acciones del PME por año escolar, vinculadas a un estándar ya seleccionado, con meta, responsable, plazos, presupuesto en CLP entero (ADR-006) y requisito de evidencia (sin adjuntos todavía).

## Qué se hizo

- Tabla `pme_accion` (migración `0013`): establecimiento, año, estándar seleccionado (FK `RESTRICT`), nombre, descripción, meta, responsable, fechas de inicio y término, `presupuesto_clp` entero no negativo y `requiere_evidencia`.
- Reglas de dominio (`domain/pme/reglas.py`): normalización de textos, coherencia de fechas y presupuesto no negativo.
- Casos de uso: crear, listar (por año y filtro opcional de estándar), actualizar (incluido cambio de estándar mientras siga seleccionado) y eliminar. El año cerrado bloquea escrituras y permite lectura.
- **Guardia de selección**: retirar un estándar con acciones asociadas devuelve **409** legible; la FK `RESTRICT` es la red de seguridad.
- API `/api/establecimientos/{id}/pme/acciones` (`GET` con `pme.leer`; `POST`, `PATCH`, `DELETE` con `pme.editar`) y auditoría `pme.accion.creada/actualizada/eliminada`.
- Pantalla `/acciones` («Acciones PME»): año, formulario único para crear/editar con estándar, nombre, meta, responsable, descripción, fechas, presupuesto y casilla de evidencia; tabla con plazo, presupuesto formateado en CLP e insignia de evidencia. Entrada nueva en el menú.
- **10 pruebas nuevas de backend** (264 en total) y **3 de frontend** (49 en total). La matriz RBAC incluye el listado de acciones.

## Archivos

- `src/prismapme/domain/pme/reglas.py`.
- `src/prismapme/infrastructure/db/models/pme.py`, `migrations/versions/0013_acciones_pme.py`.
- `src/prismapme/application/pme.py` — acciones y guardia al retirar estándar.
- `src/prismapme/interfaces/api/routes/pme_acciones.py`, `router.py`.
- `frontend/src/features/pme/{api.ts,PaginaAcciones.tsx,PaginaAcciones.test.tsx}`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx}`.
- `tests/test_pme_acciones_api.py`, `tests/test_matriz_rbac.py`.
- Plan, backlog y estado.

## Decisiones

- **La acción cuelga de un estándar seleccionado del año**: evita acciones huérfanas o fuera de la priorización; si el estándar no está en la selección, devuelve 409.
- **Responsable como texto**: el PME suele nombrar un rol o persona («Encargada de convivencia», «UTP»). Ligarlo a `Usuario` queda como posible mejora cuando existan responsables con cuenta en todos los establecimientos.
- **Presupuesto entero en CLP**: ADR-006; se rechaza negativo con 422.
- **Fechas opcionales**: una acción puede planificarse sin fechas; si ambas vienen, término no puede ser anterior a inicio.
- **Sin adjuntos**: solo se registra el requisito (`requiere_evidencia`); la carga documental llega en Fase 6.

## Pendientes

- **T2.4**: planes locales, reuniones, acuerdos y firma de asistencia reutilizando F1.6.2.
- Editar fechas para dejarlas vacías no está permitido por API (null significa «no cambiar» en `PATCH`); limpiar fechas queda como mejora.
- Ligar `responsable` a un usuario del sistema si negocio lo exige.
- Siguen abiertos el Manual de Buenas Prácticas Docentes, ADR-005 y ADR-008.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 264 passed · cobertura 92.07%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 72 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
cd frontend; npm run test:coverage             # 49 passed · 85.95/76.17/85.62/85.69
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba manual: seleccionar estándares 8.2 y 1.1; crear acción con presupuesto 250000 y fechas; intentar crear sobre 2.1 sin seleccionar (409); editar y mover a 1.1; intentar retirar 8.2 con acción (409); eliminar acción y retirar 8.2 (204); cerrar el año y comprobar 409 en escrituras.

## Siguiente paso

T2.4 — planes locales, reuniones, acuerdos y firma de asistencia reutilizando los accesos públicos y la evidencia de F1.6/F1.7.
