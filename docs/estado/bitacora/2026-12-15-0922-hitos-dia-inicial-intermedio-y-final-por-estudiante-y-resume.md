---
fecha: 2026-12-15 09:22
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 4
slice: T4.2
tipo: feature
resumen: Hitos DIA inicial, intermedio y final por estudiante y resumen por curso
---

# Hitos DIA inicial, intermedio y final por estudiante y resumen por curso

## Objetivo

Implementar la gestión de los 3 hitos anuales del DIA (inicial, intermedio y final) por estudiante y por curso, con un resultado único por estudiante, hito y año; puntaje global y/o por indicador; y año cerrado en solo lectura.

## Qué se hizo

- **Dominio** (`domain/academico/dia.py`): enum `HitoDia` (`INICIAL`, `INTERMEDIO`, `FINAL`), validación de puntajes en escala 0..100 con redondeo a 2 decimales, normalización de nombres de indicadores, rechazo de duplicados (sin distinguir mayúsculas) y regla «puntaje global o al menos un indicador».
- **Modelos y migración `0020_resultados_dia`**:
  - `resultado_dia`: único por `(anio_escolar_id, estudiante_id, hito)`, con `puntaje_global` opcional.
  - `resultado_dia_indicador`: nombre y puntaje por indicador, único por resultado y nombre, con `ON DELETE CASCADE`.
  - Ambas con `establecimiento_id`; la cabecera y los indicadores con `anio_escolar_id`.
- **Casos de uso** (`application/dia.py`): crear, consultar detalle, actualizar (puntaje global y/o reemplazo de indicadores), eliminar, listar con filtros por hito, curso y estudiante, y resumen por curso del hito elegido (estudiantes, con resultado y promedio de puntajes globales).
- **API** (`routes/dia.py`): CRUD de `/resultados-dia` y `GET /resultados-dia/resumen`, con permisos `academico.editar` para escritura y `academico.leer` para lectura, y auditoría `resultado_dia.*`.
- **Año cerrado**: bloquea crear, actualizar y eliminar con 409; listado, detalle y resumen siguen disponibles.
- **Protección de nómina**: eliminar un estudiante con resultados DIA devuelve 409; primero hay que eliminarlos.
- **Frontend** `/dia`: se habilita el módulo en el menú; filtros por año, hito y curso; resumen por curso; formulario para registrar o editar (puntaje global e indicadores en líneas `Nombre: puntaje`); tabla de resultados con editar y eliminar; todo en solo lectura si el año está cerrado.
- **10 pruebas backend nuevas (324 en total)** y **3 frontend (64 en total)**.

## Archivos

- `src/prismapme/domain/academico/dia.py` — reglas DIA.
- `src/prismapme/infrastructure/db/models/dia.py` y `models/__init__.py`.
- `migrations/versions/0020_resultados_dia.py`.
- `src/prismapme/application/dia.py` y `application/academico.py`.
- `src/prismapme/interfaces/api/routes/dia.py` y `router.py`.
- `frontend/src/features/dia/{api.ts,PaginaDia.tsx,PaginaDia.test.tsx}`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx}`.
- `tests/test_dia_api.py` y `tests/test_dia_dominio.py`.
- Plan, backlog y estado.

## Decisiones

- **Un resultado por estudiante, hito y año**: restricción única en base y 409 en caso de duplicado; mismo estudiante en otro hito sí se permite.
- **Escala común 0..100**: los puntajes globales y por indicador se guardan redondeados a 2 decimales para que los 3 cortes sean comparables. Se rechazan valores fuera de rango o no finitos.
- **Puntaje global o indicadores (o ambos)**: un resultado sin contenido se rechaza con 422. En actualización, si se envían indicadores, reemplazan a los anteriores; si no se envían, se conservan. El hito y el estudiante no se modifican (para cambiarlos se elimina y se crea otro).
- **Indicadores con nombre libre, sin catálogo**: se normalizan espacios y no se admiten repetidos por resultado; quedan listos para las agregaciones comparativas de T4.3.
- **Resumen por curso** simple para gestión: cuenta estudiantes del curso, cuántos tienen resultado en el hito y promedio de los puntajes globales presentes (los resultados con solo indicadores no afectan el promedio global).
- **Permisos reutilizados**: `academico.editar` (Sostenedor, Director y UTP) y `academico.leer` (Docente ve en solo lectura; Psicosocial no accede). No se agregaron permisos al catálogo.
- **Proteger borrado de estudiante** con 409 si tiene resultados DIA, en lugar de dejar que falle la clave foránea.

## Pendientes

- **Siguiente: T4.3** — agregaciones comparativas (estudiante vs. sí mismo, curso vs. curso, nivel/ciclo vs. nivel/ciclo) en dominio/casos de uso, sin interfaz.
- Después **T4.4**: motor de gráficas comparativas en React con filtros y exportación sobre `/dia`.
- No hay carga de resultados DIA desde archivo (el importador T4.1 cubre Appoderado: notas, asistencia y anotaciones). Si se pide importar DIA, va como slice posterior.
- En el resumen por curso solo se promedian puntajes globales; el detalle por indicador queda para T4.3.
- Siguen abiertos F0.6 (Docker), ADR-005, ADR-008 y el Manual de Buenas Prácticas Docentes.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 324 passed · cobertura 92.38%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 95 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head   # aplicada 0020
.\.venv\Scripts\python.exe -m alembic check      # Sin operaciones nuevas
.\.venv\Scripts\python.exe -m alembic downgrade 0019_ingesta_appoderado; alembic upgrade head
cd frontend; npm run test:coverage             # 64 passed · 82.73/76.75/79.13/82.60
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba manual: en `/dia` elegir año e hito, verificar el resumen por curso; registrar un resultado con global 72,5 e indicadores `Lectura: 80` y `Matemática: 65`; intentar duplicarlo (409); editar y eliminar; cerrar el año y comprobar que los botones quedan deshabilitados.

## Siguiente paso

**T4.3** — agregaciones comparativas en dominio/casos de uso (estudiante vs. sí mismo, curso vs. curso, nivel/ciclo vs. nivel/ciclo) con tests y sin interfaz.
