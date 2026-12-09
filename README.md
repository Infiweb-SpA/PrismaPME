# PrismaPME

Sistema de gestión administrativa para PME (Plan de Mejoramiento Educativo) y acompañamiento escolar: ERP para establecimientos educacionales que articula gestión estratégica (PEI, Estándares Indicativos, PME y Planes Locales) con la operación diaria en aula, evaluación por hitos DIA, convivencia formativa, entrevistas con apoderados y trazabilidad documental.

## Estado

Fase de planificación. Aún no hay código. Se está cerrando la Fase 0 (fundaciones técnicas).

## Documentación

| Documento | Contenido |
|---|---|
| `docs/plan desarrollo/arquitectura_y_flujos_del_erp_escolar_pme.md` | Visión general, arquitectura, roles y flujos del sistema |
| `docs/plan desarrollo/backlog_y_lista_de_tareas_de_desarrollo_erp_pme.md` | Stack, modelo de datos y alcance funcional por fases |
| `docs/plan desarrollo/plan_de_ejecucion_y_hitos.md` | **Plan de ejecución**: slices, Definition of Done, dependencias, ADRs y control de avance |
| `docs/diagramas/esquema.excalidraw` | Diagrama de capas del dominio |
| `docs/articles-207508_estandar.pdf` | Fuente oficial del catálogo de estándares indicativos |

## Stack

- **Backend:** FastAPI con Clean Architecture (`domain/`, `application/`, `infrastructure/`, `interfaces/api/`).
- **Base de datos:** SQLite (WAL, claves foráneas activas, respaldos automatizados), abstraída vía SQLAlchemy.
- **Frontend:** React + TypeScript.
- **Despliegue:** on-premise (servicio local) y nube (VPS / contenedor) con la misma base de código.

## Cómo empezar

El orden de trabajo está en `docs/plan desarrollo/plan_de_ejecucion_y_hitos.md`. El próximo paso es cerrar los ADRs de la Fase 0 antes de escribir código.
