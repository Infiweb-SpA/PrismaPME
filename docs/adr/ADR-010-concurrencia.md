# ADR-010 — Escritores concurrentes esperados

- **Estado:** Propuesta — **requiere validación de negocio**
- **Fecha:** 2026-12-09
- **Fase:** 0 · **Slice:** F0.1
- **Afecta:** elección de motor, configuración de SQLite, diseño de F1.6, pruebas de carga

## Contexto

SQLite en modo WAL permite muchas lecturas concurrentes pero **un solo escritor a la vez**. El caso límite del sistema es una salida pedagógica o una reunión donde un curso completo firma asistencia en pocos minutos: son decenas de escrituras pequeñas en ráfaga.

Sin un número objetivo no se puede decidir si SQLite alcanza o si hay que migrar a Postgres antes de construir.

## Decisión

Fijar la expectativa antes de iniciar Fase 1 y verificarla con una prueba de carga:

| Escenario | Supuesto inicial |
|---|---|
| Usuarios simultáneos en operación normal | 30 |
| Firmas simultáneas en una salida o reunión | 40 en una ventana de 10 minutos |
| Usuarios de un mismo sostenedor en nube | 200 (pico) |
| Escrituras por segundo sostenidas | 5 |

Tratamiento de la ráfaga: encolar las firmas y confirmar al usuario de inmediato; la escritura se serializa en segundo plano. Si la prueba de carga no cumple, se migra a Postgres **antes** de Fase 1, no después.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Asumir que "SQLite alcanza" sin medir | El problema aparece en producción, con el colegio en plena salida pedagógica. |
| Migrar a Postgres por precaución | Perjudica el modo on-premise, que es requisito. |
| Limitar la concurrencia en la interfaz | El usuario no entiende por qué no puede firmar. |

## Consecuencias

### Positivas

- La decisión de motor se toma con datos, no con intuición.
- El encolado de firmas mejora la experiencia en la ráfaga.

### Costos

- Hay que construir la prueba de carga antes de la Fase 1 y mantenerla.
- El encolado agrega una pieza (cola de trabajos) que antes no estaba prevista.

## Criterios de aceptación

- [ ] Existe una prueba de carga reproducible con los números de la tabla.
- [ ] El resultado está documentado y actualiza este ADR.
- [ ] Si no cumple, se abre el ADR de migración a Postgres antes de F1.1.

## Pregunta abierta para negocio

¿Cuántos alumnos tiene el establecimiento más grande previsto y cuántos firman efectivamente en una misma actividad? El número real manda sobre el supuesto.
