# ADR-001 — Alcance multi-establecimiento por fila

- **Estado:** Aceptada
- **Aprobada:** 2026-12-09 (por instrucción del responsable del proyecto)
- **Fecha:** 2026-12-09
- **Fase:** 0 · **Slice:** F0.1
- **Afecta:** esquema de datos, capa de repositorio, Unit of Work, RBAC, respaldos

## Contexto

El sistema debe soportar un establecimiento en modo on-premise y varios establecimientos bajo un mismo sostenedor en modo nube. El rol Sostenedor necesita consolidar información de varios colegios. Al mismo tiempo, una instalación on-premise debe seguir siendo un único archivo SQLite fácil de respaldar.

## Decisión

Aislamiento **lógico por fila**. Toda tabla transaccional lleva `establecimiento_id` (obligatorio, con índice) y el alcance se aplica en la capa de repositorio y en el Unit of Work, nunca en cada endpoint.

Una instalación on-premise simplemente tiene una sola fila de establecimiento; el código es el mismo.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Una base de datos por establecimiento | Impide que el Sostenedor consolide información entre colegios, que es su función principal. Multiplica migraciones y respaldos. |
| Un esquema (schema) por establecimiento | SQLite no lo soporta; obligaría a adoptar Postgres desde el día uno. |
| Filtro por endpoint | Se olvida en un endpoint nuevo y produce fuga de datos entre colegios. |

## Consecuencias

### Positivas

- Un solo esquema y un solo respaldo en ambos modos.
- El Sostenedor puede comparar colegios sin procesos de integración.
- Migrar a Postgres más adelante no cambia el modelo.

### Costos

- El aislamiento depende de disciplina de código: hay que forzarlo en la capa de repositorio y cubrirlo con tests.
- Toda consulta agregada debe decidir explícitamente si es intra o inter-establecimiento.

## Criterios de aceptación

- [ ] El repositorio base inyecta el establecimiento activo y no permite consultas sin alcance.
- [ ] Existe un test que crea dos establecimientos con datos y verifica que ninguno ve los del otro.
- [ ] Revisar en cada ADR y slice nuevo si requiere alcance por establecimiento.
- [ ] Las entidades transaccionales tienen `establecimiento_id` con índice e integridad referencial.
