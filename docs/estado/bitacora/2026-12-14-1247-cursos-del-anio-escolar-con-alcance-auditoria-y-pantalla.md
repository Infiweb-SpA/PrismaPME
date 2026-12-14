---
fecha: 2026-12-14 12:47
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 2
slice: T2.0.1
tipo: feature
resumen: Cursos del anio escolar con alcance, auditoria y pantalla
---

# Cursos del año escolar con alcance, auditoría y pantalla

## Objetivo

Ejecutar el primer slice de la Fase 2 (T2.0.1): que un establecimiento organice la nómina en cursos por año escolar, con aislamiento entre establecimientos, nombre único dentro del año y año cerrado en solo lectura.

## Qué se hizo

- Tabla `curso` (migración `0008`): establecimiento, año escolar, nombre (80) y nivel (40); nombre único dentro del año y FK `RESTRICT` al año.
- Dominio `academico`: normalización y límites del nombre y del nivel.
- Casos de uso: crear, listar por año, actualizar y eliminar. Todas las operaciones verifican que el año pertenezca al establecimiento y aplican la regla de año cerrado.
- API `GET/POST/PATCH/DELETE /api/establecimientos/{id}/cursos` con permisos `academico.leer` y **`academico.editar`** (permiso nuevo, asignado a SOSTENEDOR, DIRECTOR y UTP).
- Auditoría `curso.creado`, `curso.actualizado` y `curso.eliminado` con establecimiento y año.
- Pantalla `/cursos`: selector de año, alta, edición en línea, eliminación con confirmación y aviso de solo lectura para años cerrados. Entrada nueva en el menú.
- **9 pruebas nuevas de backend** (219 en total) y **3 de frontend** (37 en total). La matriz RBAC incluye los endpoints de cursos y deriva la expectativa del catálogo.

## Archivos

- `src/prismapme/domain/academico/__init__.py`.
- `src/prismapme/infrastructure/db/models/academico.py`, `migrations/versions/0008_cursos.py`.
- `src/prismapme/application/academico.py`.
- `src/prismapme/interfaces/api/routes/academico.py`, `router.py`.
- `src/prismapme/domain/seguridad/catalogo.py` — `academico.editar`.
- `frontend/src/features/academico/{api.ts,PaginaCursos.tsx,PaginaCursos.test.tsx}`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx}`.
- `tests/test_cursos_api.py`, `tests/test_matriz_rbac.py`.
- Plan, backlog y estado.

## Decisiones

- **Nombre único por año, no por establecimiento**: dos años pueden repetir «1° Medio A»; el mismo año no.
- **El año manda la editabilidad**: crear, editar y eliminar usan la regla existente `exigir_editable`. Un año cerrado devuelve 409 aunque el permiso exista.
- **Permiso propio para escribir**: `academico.leer` ya existía; agregar `academico.editar` evita que un rol de solo lectura herede la gestión. DOCENTE conserva lectura.
- **Eliminar curso queda simple por ahora**: T2.0.2 agregará estudiantes con FK `RESTRICT`; en ese slice hay que traducir la restricción a un 409 claro en vez de un 500.
- **La pantalla edita en línea**: evita un formulario aparte y mantiene el foco en el año seleccionado.

## Pendientes

- **T2.0.2**: estudiantes por año y curso, RUN válido y único dentro del año; bloquear el borrado de cursos con estudiantes con un 409 legible.
- **T2.0.3**: apoderados y vínculo con parentesco y titular.
- Al desplegar en una base existente, `sembrar_catalogo` (demo o script) debe correr para crear `academico.editar` y sus asignaciones.
- Sigue abierta la validación del RUN de F1.6 contra la nómina: se desbloquea al cerrar T2.0.3.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 219 passed · cobertura 92.25%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 64 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
cd frontend; npm run test:coverage             # 37 passed · 84.47/74.03/82.35/84.33
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba manual del flujo: crear establecimiento y año activo, crear «1° Medio A», repetir el nombre (409), crear «1° Medio B», editar el nivel, cerrar el año e intentar crear otro curso (409), eliminar un curso del año editable.

## Siguiente paso

T2.0.2 — estudiantes por año y curso, con RUN validado por módulo 11 y único dentro del año, y protección del borrado de cursos con estudiantes.
