---
fecha: 2026-12-15 09:45
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 4
slice: T4.3
tipo: feature
resumen: Comparativas estudiante, curso y nivel sobre DIA, Appoderado y talleres
---

# Comparativas estudiante, curso y nivel sobre DIA, Appoderado y talleres

## Objetivo

Implementar la lógica de negocio (dominio, casos de uso y API de solo lectura) de las tres comparativas de T4.3 —estudiante vs. sí mismo, curso vs. curso y nivel/ciclo vs. nivel/ciclo— con pruebas y **sin interfaz React** (esa es T4.4).

## Qué se hizo

- **Dominio** (`domain/academico/comparativas.py`): funciones puras `resumir` (cantidad, promedio, mínimo y máximo), `distribucion_logros` (bajo `<50`, medio `50..69,99`, alto `>=70`), `calcular_variacion`, `clasificar_tendencia` (`MEJORA`, `ESTABLE`, `DESCENSO`, `SIN_DATOS`) y `calcular_tramos` (pares consecutivos inicial → intermedio → final).
- **Casos de uso** (`application/comparativas.py`):
  - **Estudiante vs. sí mismo**: puntaje global y por indicador en los 3 hitos, variación y tendencia por tramo y total (inicial → final), notas y asistencia por período importado de Appoderado (más promedio general) y promedio de `% de logro` en evaluaciones de talleres.
  - **Curso vs. curso**: para cada curso del año, métricas DIA por hito (con resultado, promedio, mínimo, máximo, distribución por tramos y promedio por indicador), promedio de notas/asistencia de Appoderado y promedio de `% de logro` en talleres.
  - **Nivel vs. nivel**: agrupa los cursos por `Curso.nivel` (vacío → «Sin nivel»), lista sus cursos y calcula las mismas métricas sobre la unión de estudiantes del nivel.
- **API** (`routes/comparativas.py`, solo GET con permiso `academico.leer`):
  - `GET /api/establecimientos/{id}/comparativas/estudiante/{estudiante_id}?anio_escolar_id=`
  - `GET /api/establecimientos/{id}/comparativas/cursos?anio_escolar_id=`
  - `GET /api/establecimientos/{id}/comparativas/niveles?anio_escolar_id=`
- **8 pruebas nuevas (332 en total)**: 4 de dominio puro y 4 de API/integración (con DIA, importación de Appoderado y evaluación de taller reales, permisos y aislamiento entre establecimientos).

## Archivos

- `src/prismapme/domain/academico/comparativas.py` — estadísticas, distribución, variaciones y tendencias.
- `src/prismapme/application/comparativas.py` — agregaciones por estudiante, curso y nivel.
- `src/prismapme/interfaces/api/routes/comparativas.py` y `router.py`.
- `tests/test_comparativas_dominio.py` y `tests/test_comparativas_api.py`.
- Plan, backlog y estado.

## Decisiones

- **T4.3 sin interfaz de usuario, pero con API de solo lectura** para que T4.4 consuma directamente los endpoints sin volver a tocar el dominio. No hay escrituras ni auditoría nueva.
- **Escala única 0..100 con tramos explícitos**: bajo `< 50`, medio `50..69,99`, alto `>= 70`, definidos en dominio para que T4.4 los muestre tal cual.
- **Tendencia sin umbral arbitrario**: variación positiva → `MEJORA`, negativa → `DESCENSO`, cero → `ESTABLE`, faltan datos → `SIN_DATOS`. La variación total compara `INICIAL` con `FINAL`; los tramos son siempre pares consecutivos.
- **Las métricas ignoran datos ausentes** en lugar de rellenar con cero: un curso sin resultados DIA tiene `promedio_global = null` y `con_resultado = 0`; un estudiante sin evaluación tiene `promedio_logro = null`.
- **Indicadores promediados por nombre** dentro de cada hito y grupo, con `cantidad` para saber sobre cuántos resultados se calculó.
- **Períodos académicos ordenados por primera aparición en la importación** (`creado_en`, `id`), porque el registro de Appoderado no trae fecha de período. Si varias filas caen en el mismo período se agrupan y promedian notas y asistencia por separado.
- **Nivel = texto normalizado de `Curso.nivel`**; los cursos sin nivel se agrupan en «Sin nivel» y los niveles se ordenan alfabéticamente.
- **Alertas y convivencia fuera de T4.3**: aún no existen datos de Fase 5; la comparativa curricular cubre DIA, Appoderado y logro de talleres.

## Pendientes

- **Siguiente: T4.4** — motor de gráficas comparativas en React sobre `/dia`, con filtros de año/curso y exportación, consumiendo los endpoints de T4.3.
- Los períodos de Appoderado se ordenan por importación, no por calendario (falta un campo de fecha en T4.1).
- La comparativa de curso/nivel no desglosa asistencia por período ni distribución de asistencia; solo promedio general. Refinar si negocio lo pide.
- Sin exportación en backend; T4.4 la resuelve desde el frontend.
- Siguen abiertos F0.6 (Docker), ADR-005, ADR-008 y el Manual de Buenas Prácticas Docentes.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 332 passed · cobertura 92.94%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 98 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic check    # Sin cambios de esquema en T4.3
cd frontend; npm run test:coverage             # 64 passed (sin cambios de frontend)
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba manual: con un año que tenga cursos «5° Básico A/B» y «8° Básico A», resultados DIA en al menos dos hitos, una importación de Appoderado y una evaluación de taller, consultar los tres endpoints de `/comparativas` y verificar promedios, distribución por tramos, variaciones y agrupación por nivel.

## Siguiente paso

**T4.4** — motor de gráficas comparativas en React (`/dia`) con filtros por año/curso y exportación, usando las comparativas de T4.3.
