---
fecha: 2026-12-14 14:36
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 2
slice: T2.1
tipo: feature
resumen: Catalogo de 58 estandares oficiales con trazabilidad al PDF
---

# Catálogo de 58 estándares oficiales con trazabilidad al PDF

## Objetivo

Ejecutar T2.1: cargar el catálogo oficial de Estándares Indicativos de Desempeño con trazabilidad verificable a la fuente y validación funcional, corrigiendo el conteo del borrador si la fuente oficial lo contradice.

## Qué se hizo

- **Corrección de la fuente**: el plan hablaba de 34 estándares; el PDF oficial (`docs/articles-207508_estandar.pdf`, Decreto Supremo de Educación N° 27/2020) contiene **58** en 4 dimensiones y 12 subdimensiones (14 + 16 + 16 + 12). Se documenta en **ADR-014** y se corrigen plan, backlog, arquitectura y estado.
- Extracción validada contra el PDF: los 58 enunciados coinciden carácter por carácter y cada uno guarda la página física del PDF (33, 41, 47, 55, 61, 69, 79, 85, 93, 103, 109, 115).
- Tablas globales `dimension_estandar`, `subdimension_estandar` y `estandar_indicativo` (migración `0011`). La migración crea el esquema **e inserta los 58 estándares**; es reversible.
- Copia canónica en `domain/pme/catalogo.py` con `validar_catalogo()` (4 dimensiones, 12 subdimensiones, 58 códigos únicos, conteos por subdimensión, enunciados terminados en punto).
- Carga idempotente en `application/pme.sembrar_catalogo` y `scripts/cargar_catalogo.py`.
- API de solo lectura `GET /api/catalogo/estandares` (árbol por dimensión y subdimensión) y `GET /api/catalogo/estandares/{codigo}`, con permiso global `pme.leer` (SOSTENEDOR, DIRECTOR y UTP; DOCENTE y PSICOSOCIAL reciben 403).
- Pantalla `/pme` habilitada: fuente visible, búsqueda por código o texto y tabla con código, enunciado y página del PDF.
- **9 pruebas nuevas de backend** (247 en total) y **2 de frontend** (45 en total). Una prueba ejecuta la migración en una base temporal y compara los 58 estándares con la copia canónica.

## Archivos

- `src/prismapme/domain/pme/catalogo.py` — definición canónica y validación.
- `src/prismapme/infrastructure/db/models/pme.py`, `migrations/versions/0011_catalogo_estandares.py`.
- `src/prismapme/application/pme.py`, `src/prismapme/interfaces/api/routes/pme.py`, `router.py`.
- `scripts/cargar_catalogo.py`.
- `frontend/src/features/pme/{api.ts,PaginaEstandares.tsx,PaginaEstandares.test.tsx}`, `App.tsx`, `Layout.tsx`, `estilos.css`.
- `tests/test_catalogo_estandares.py`, `tests/test_matriz_rbac.py`.
- `docs/adr/ADR-014-catalogo-de-estandares.md`, `docs/adr/README.md`, plan, backlog, arquitectura, `AGENTS.md` y estado.

## Decisiones

- **Cargar 58, no 34**: la fuente oficial manda; el riesgo de «catálogo mal cargado» era real y se resolvió documentándolo en ADR-014.
- **Página física del PDF, no la impresa**: el lector abre el archivo y salta a la página indicada; se etiqueta como «Pág. PDF».
- **Datos en la migración y copia canónica en dominio**: la base queda cargada con `alembic upgrade head` aunque no se ejecute el script, y el script sirve para actualizar.
- **Catálogo global sin establecimiento ni año**: es referencia (como roles y permisos), no dato transaccional.
- **Permiso `pme.leer`**: el catálogo no es público; lo consume quien planifica.

## Pendientes

- **T2.2**: selección anual de estándares e indicadores priorizados.
- **Manual de Buenas Prácticas Docentes**: se menciona en el backlog pero no está en este PDF; requiere su propia fuente y slice/ADR.
- El umbral de cobertura de frontend se mantuvo (85.67% enunciados). Siguen abiertos ADR-005 y ADR-008.
- La importación de estándares de Educación Parvularia y Media Técnico-Profesional (otros decretos) queda fuera de alcance.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 247 passed · cobertura 92.19%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 69 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
cd frontend; npm run test:coverage             # 45 passed · 85.67/75.48/84.78/85.46
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Prueba de la migración en base temporal: `4 dimensiones · 12 subdimensiones · 58 estándares`; `cargar_catalogo.py` corre idempotente sobre la misma base; `downgrade 0010` y nuevo `upgrade head` funcionan.

Validación contra el PDF: comparación automatizada de códigos, enunciados y páginas → **0 diferencias**.

## Siguiente paso

T2.2 — selección anual de estándares e indicadores priorizados por establecimiento y año.
