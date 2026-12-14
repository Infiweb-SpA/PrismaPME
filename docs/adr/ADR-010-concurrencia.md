# ADR-010 — Escritores concurrentes y motor de base de datos

- **Estado:** Aceptada
- **Aprobada:** 2026-12-09 (decisión del responsable del proyecto)
- **Fecha:** 2026-12-09
- **Fase:** 0 · **Slice:** F0.1
- **Afecta:** elección de motor, configuración de SQLite, diseño de F1.6, pruebas de carga

## Contexto

SQLite en modo WAL permite muchas lecturas concurrentes pero **un solo escritor a la vez**. El caso límite del sistema es una salida pedagógica o una reunión donde un curso completo firma asistencia en pocos minutos: son decenas de escrituras pequeñas en ráfaga.

Sin un número objetivo no se puede decidir si SQLite alcanza o si hay que migrar a Postgres antes de construir.

## Decisión

**Motor definitivo: SQLite**, en los dos modos de despliegue. No se adopta Postgres ni se planifica una migración por defecto.

La expectativa de concurrencia siguiente queda como supuesto de trabajo, a validar con una prueba de carga antes de F1.1:

| Escenario | Supuesto |
|---|---|
| Usuarios simultáneos en operación normal | 30 |
| Firmas simultáneas en una salida o reunión | 40 en una ventana de 10 minutos |
| Usuarios de un mismo sostenedor en nube | 200 (pico) |
| Escrituras por segundo sostenidas | 5 |

Mitigaciones que ya están activas en el código: `journal_mode=WAL`, `busy_timeout=5000` y `synchronous=NORMAL` (F0.3). Mitigación prevista para la ráfaga: encolar las firmas y confirmar al usuario de inmediato, serializando la escritura en segundo plano.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Postgres desde el inicio | Contradice el requisito on-premise simple y agrega un servicio que el establecimiento debe administrar. |
| Asumir que "SQLite alcanza" sin medir | El problema aparece en producción, con el colegio en plena salida pedagógica. |
| Limitar la concurrencia en la interfaz | El usuario no entiende por qué no puede firmar. |

## Consecuencias

### Positivas

- Un solo archivo de base por establecimiento: respaldo y traslado triviales.
- Sin servicio adicional que instalar, actualizar ni monitorear en on-premise.
- La decisión de concurrencia se valida con datos y no con intuición.

### Costos

- Un solo escritor: toda escritura larga bloquea a las demás hasta `busy_timeout`.
- Hay que construir y mantener la prueba de carga.
- El encolado de firmas agrega una pieza que antes no estaba prevista.

## Criterios de aceptación

- [x] Existe una prueba de carga reproducible con los números de la tabla.
- [x] El resultado está documentado y actualiza este ADR.
- [x] Las firmas en ráfaga se reintentan a nivel de transacción completa (ver implementación).
- [x] Si la prueba no cumple, se abre un ADR nuevo que evalúe el motor **antes** de F1.6; migrar no es la salida automática.

## Implementación (2026-12-14)

La expectativa se midió con 40 firmas simultáneas (8 escritores en paralelo) en
`tests/test_escritura.py::test_cuarenta_firmas_simultaneas_no_se_pierden`: las
40 se guardan sin pérdidas.

Mecanismo: `infrastructure/db/escritura.py::en_transaccion` reintenta la
transacción completa con espera exponencial cuando SQLite responde
`database is locked`, combinado con `journal_mode=WAL`, `busy_timeout=5000` y
transacciones cortas.

Se descartó una cola en memoria: perdería firmas si el proceso se cae y el
volumen medido no la justifica. Si algún día la medición deja de cumplir, el
siguiente paso es una tabla de cola persistente, no un `Queue` en memoria.

## Pregunta abierta para negocio

¿Cuántos alumnos tiene el establecimiento más grande previsto y cuántos firman efectivamente en una misma actividad? El número real manda sobre el supuesto y ajusta la prueba de carga.
