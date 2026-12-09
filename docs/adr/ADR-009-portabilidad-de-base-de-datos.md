# ADR-009 — SQLAlchemy agnóstico de dialecto

- **Estado:** Aceptada
- **Aprobada:** 2026-12-09 (por instrucción del responsable del proyecto)
- **Fecha:** 2026-12-09
- **Fase:** 0 · **Slice:** F0.1
- **Afecta:** capa de datos, migraciones, pruebas

## Contexto

SQLite es la base de operación por su simplicidad de despliegue y respaldo. Sin embargo admite un solo escritor, y el sistema tiene ráfagas de escritura (firmas simultáneas de un curso). Si la concurrencia lo exige, se debe poder migrar a Postgres sin reescribir la capa de datos.

## Decisión

Usar SQLAlchemy 2.0 en modo ORM/Core **sin características exclusivas de SQLite** en el modelo de negocio. Las diferencias de dialecto se aíslan en:

- Un módulo de inicialización de conexión que aplica los pragmas de SQLite (`journal_mode=WAL`, `foreign_keys=ON`).
- Migraciones Alembic escritas de forma portable.
- Tipos genéricos (`String`, `DateTime` con zona horaria, `JSON` solo donde el dialecto lo soporte).

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Adoptar Postgres desde el día uno | Contradice el requisito de instalación on-premise simple. |
| SQL crudo optimizado para SQLite | Bloquea la migración y concentra riesgo en strings. |
| ORM con tipos específicos de SQLite | Migrar obligaría a reescribir el esquema. |

## Consecuencias

### Positivas

- La migración a Postgres queda como cambio de configuración más ajustes puntuales.
- Las pruebas pueden correr contra SQLite sin servidor.

### Costos

- Se renuncia a optimizaciones específicas del motor.
- Hay que vigilar que ninguna migración introduzca sintaxis exclusiva.

## Criterios de aceptación

- [ ] La configuración de conexión está centralizada por dialecto.
- [ ] La suite de pruebas usa SQLite en archivo temporal.
- [ ] Existe un documento corto de "qué cambiar para migrar a Postgres".
- [ ] Cada migración se prueba con `upgrade` y `downgrade`.
