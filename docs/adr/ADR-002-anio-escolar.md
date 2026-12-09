# ADR-002 — Año escolar como entidad propia

- **Estado:** Aceptada
- **Aprobada:** 2026-12-09 (por instrucción del responsable del proyecto)
- **Fecha:** 2026-12-09
- **Fase:** 0 · **Slice:** F0.1
- **Afecta:** esquema de datos, selección PME, hitos DIA, presupuesto, dashboards, cierre de año

## Contexto

Todo el dominio es anual: la selección de estándares PME se hace por año, los tres hitos DIA son cortes del año, las acciones tienen plazos dentro del año y el presupuesto se ejecuta por año. El modelo original no tenía una entidad que representara ese ciclo, por lo que el cambio de año habría roto consultas históricas y comparativas.

## Decisión

Entidad `anio_escolar` con estados `PLANIFICACION`, `ACTIVO` y `CERRADO`, propiedad de un establecimiento. Solo puede haber **un año activo por establecimiento**. Cerrar un año lo deja en solo lectura. Crear uno nuevo copia estructura y catálogos, nunca datos transaccionales.

Toda entidad transaccional referencia `anio_escolar_id`.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Guardar solo fechas (`inicio`, `fin`) en cada registro | No permite agrupar por ciclo ni comparar año contra año sin recalcular rangos. |
| Usar el año calendario implícito (`strftime('%Y')`) | El año escolar cruza diciembre y marzo; además impide planificar el año siguiente mientras el actual está activo. |
| Múltiples años activos a la vez | Genera ambigüedad en dashboards y en la selección de estándares. |

## Consecuencias

### Positivas

- Las comparativas históricas y el cierre de año quedan resueltos por diseño.
- El establecimiento puede planificar el año siguiente sin tocar el activo.
- Los dashboards siempre tienen un contexto temporal explícito.

### Costos

- Toda consulta de negocio debe filtrar por año; es una condición adicional al alcance por establecimiento.
- Hay que definir y probar el proceso de cierre y de copia de estructura.

## Criterios de aceptación

- [ ] Restricción de unicidad: un solo año `ACTIVO` por establecimiento.
- [ ] Un año `CERRADO` rechaza escrituras.
- [ ] Crear un año nuevo no copia registros transaccionales.
- [ ] Las entidades transaccionales referencian `anio_escolar_id` con integridad referencial.
