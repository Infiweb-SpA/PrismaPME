# ADR-014 — Catálogo de estándares desde la fuente oficial (58, no 34)

- **Estado:** Aceptada
- **Fecha:** 2026-12-14
- **Fase:** 2 · **Slice:** T2.1
- **Afecta:** catálogo PME, T2.2 (selección anual), T2.3 (acciones PME), reportes de Fase 6

## Contexto

El plan y el backlog hablaban de «34 estándares indicativos (4 dimensiones, 12 subdimensiones)» y la tabla de riesgos exigía validación funcional contra el PDF oficial con trazabilidad por registro.

Al inspeccionar la fuente oficial (`docs/articles-207508_estandar.pdf`, Decreto Supremo de Educación N° 27/2020, MINEDUC 2021) se comprueba que contiene **58 estándares**, no 34:

| Dimensión | Subdimensiones | Estándares |
|---|---|---|
| Liderazgo | 1-3 | 6 + 5 + 3 = 14 |
| Gestión pedagógica | 4-6 | 5 + 6 + 5 = 16 |
| Formación y convivencia | 7-9 | 5 + 6 + 5 = 16 |
| Gestión de recursos | 10-12 | 5 + 4 + 3 = 12 |
| **Total** | **12** | **58** |

El documento también menciona estándares para Educación Parvularia y Media Técnico-Profesional, pero remite a otros decretos; no forman parte de este catálogo.

## Decisión

**Cargar los 58 estándares del PDF oficial, con su enunciado literal y la página física del PDF como trazabilidad.**

- Tablas globales `dimension_estandar`, `subdimension_estandar` y `estandar_indicativo` (catálogo de referencia sin establecimiento ni año, como roles y permisos).
- Cada estándar guarda `codigo` (1.1 a 12.3), `enunciado`, `fuente_documento`, `fuente_archivo` y `fuente_pagina`.
- La migración `0011` crea el esquema **e inserta los 58 estándares** con su propia copia literal (instantánea), de modo que cualquier base actualizada con `alembic upgrade head` queda con el catálogo.
- La copia canónica vive en `domain/pme/catalogo.py`; `application/pme.sembrar_catalogo` y `scripts/cargar_catalogo.py` lo cargan o actualizan de forma idempotente.
- API de solo lectura `GET /api/catalogo/estandares` (árbol por dimensión y subdimensión) y `GET /api/catalogo/estandares/{codigo}`, con permiso global `pme.leer`.
- Pantalla `/pme` con búsqueda por código o texto y la página del PDF en cada fila.
- Validación: una prueba compara la migración con la copia canónica (4 dimensiones, 12 subdimensiones, 58 estándares con enunciados y páginas); los conteos por subdimensión se verifican contra la tabla oficial. La extracción contra el PDF se corrió al cargar y dio 0 diferencias.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Mantener 34 estándares | Contradice la fuente oficial; faltarían 24 estándares y la selección PME quedaría incompleta. |
| Cargar solo estándares de establecimientos (excluyendo sostenedor) | El decreto no viene así: 1.1-1.6 son del sostenedor dentro de la dimensión Liderazgo; excluirlos rompe la estructura de 4 dimensiones/12 subdimensiones. |
| Parsear el PDF en cada arranque | Agrega una dependencia (`pypdf`) en producción y vuelve la carga no determinista; la instantánea en migración es reproducible. |
| Guardar el enunciado solo en la copia de dominio | Una base sin ejecutar el script quedaría vacía; la migración garantiza el catálogo. |

## Consecuencias

### Positivas

- El catálogo coincide exactamente con el PDF oficial y cada fila dice dónde verificarlo.
- La UI y la API muestran la fuente, no solo el texto.
- Una futura actualización del decreto se implementa como nueva migración y nuevo ADR.

### Costos

- El conteo de 34 queda corregido a 58 en plan, backlog y arquitectura.
- El Manual de Buenas Prácticas Docentes mencionado en el backlog no está en este PDF; queda pendiente como fuente separada.
- Los enunciados se replican en migración, dominio y pruebas; la prueba de coincidencia detecta divergencias.

## Criterios de aceptación

- [x] 4 dimensiones, 12 subdimensiones y 58 estándares con códigos 1.1-12.3.
- [x] Cada estándar con su página del PDF oficial.
- [x] `alembic upgrade head` deja el catálogo cargado y la migración es reversible.
- [x] Carga idempotente por script.
- [x] API y pantalla de consulta con permiso `pme.leer`.
- [ ] Catálogo del Manual de Buenas Prácticas Docentes (fuente distinta, no está en este PDF).
