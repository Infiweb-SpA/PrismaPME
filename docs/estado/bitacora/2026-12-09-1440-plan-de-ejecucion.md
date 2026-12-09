---
fecha: 2026-12-09 14:40
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 0
slice: planificacion
tipo: planificacion
resumen: Plan de ejecucion por slices y backlog recortado
---

# Plan de ejecución por slices y backlog recortado

## Objetivo

Convertir la documentación inicial (visión + backlog de 23 tareas en 6 fases) en un plan ejecutable: saber qué se construye primero, cómo se entrega y cuándo está terminado. El backlog original tenía checkboxes sin criterio de aceptación y el frontend aparecía recién en Fase 4.

## Qué se hizo

- Se creó el plan de ejecución con Fase 0 (fundaciones), Fase 1 recortada en 10 slices verticales y Fases 2-6 esbozadas con dependencias.
- Se definió un Definition of Ready y un Definition of Done único para todos los slices.
- Se agregaron las 10 decisiones arquitectónicas iniciales como registro de ADR (aún sin redactar).
- Se reescribió el backlog: Fase 0 nueva, Fase 1 de 4 a 10 tareas, `anio_escolar` agregada al modelo core, T2.0 (CRUD de nómina), T5.0 (configuración de reglas) y división de T4.3/T4.4 y T6.3.
- Se reescribió el README como índice de documentación.

## Archivos

- `docs/plan desarrollo/plan_de_ejecucion_y_hitos.md` — nuevo, 299 líneas.
- `docs/plan desarrollo/backlog_y_lista_de_tareas_de_desarrollo_erp_pme.md` — reescrito.
- `README.md` — reescrito.

## Decisiones

- Se adopta entrega por **slice vertical** en lugar de backend-first.
- Se agrega **Fase 0** antes de la Fase 1, porque sin fundaciones cada fase siguiente paga deuda de infraestructura.
- Se separa "qué" (backlog) de "cómo" (plan de ejecución) para que cada documento tenga una sola responsabilidad.

## Pendientes

- F0.1: redactar y aprobar ADR-001 a ADR-010.

## Verificación

Verificación cruzada de IDs entre plan y backlog: 41 IDs del plan existen en el backlog.

## Siguiente paso

F0.1 — redactar los 10 ADR.
