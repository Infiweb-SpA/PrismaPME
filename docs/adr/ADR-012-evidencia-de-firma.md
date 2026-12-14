# ADR-012 — Evidencia de firma con huella SHA-256 y registro append-only

- **Estado:** Aceptada
- **Aprobada:** 2026-12-14 (alcance del slice F1.7 en el plan de ejecución)
- **Fecha:** 2026-12-14
- **Fase:** 1 · **Slice:** F1.7
- **Afecta:** F1.6.1, F1.6.2, F1.6.3, T2.4, T5.4 y el expediente de la Fase 6
- **Complementa:** ADR-005 (firma como evidencia interna)

## Contexto

ADR-005 define **qué** guarda una firma (hash SHA-256, timestamp UTC, IP, dispositivo, método, RUN y token usado) y que el registro es append-only. Falta decidir **cómo** se calcula la huella, cómo se verifica después y cómo se reutiliza en los tres flujos públicos y en el expediente.

El enlace público (ADR-011) ya guarda el registro de la firma. Ese registro no sirve como evidencia por sí solo: no prueba integridad (se puede alterar el nombre o el título del acta sin dejar rastro) y su tabla no es inmutable (recibe el `CASCADE` de la sesión).

## Decisión

**Una tabla `evidencia_firma` separada, append-only, con una huella SHA-256 de carga canónica y verificación por recálculo.**

### Campos

| Campo | Qué guarda |
|---|---|
| `hash_sha256` | Huella SHA-256 del acto firmado |
| `version_huella` | Versión del formato de la carga (`1`) |
| `firmado_en` | Timestamp UTC, igual al momento del registro |
| `ip` | IP de origen |
| `dispositivo` | `User-Agent` recibido, truncado a 300 caracteres |
| `metodo` | `PANTALLA` o `ENLACE` |
| `run` | RUN normalizado del firmante |
| `token_hash` | SHA-256 del token usado; **nunca** el token en claro |
| `registro_publico_id`, `sesion_publica_id`, `establecimiento_id`, `anio_escolar_id` | Vínculo con el acto y su alcance |

### Huella canónica

La carga es un JSON con claves ordenadas, sin espacios y codificado en UTF-8. Incluye los campos de la evidencia **y** los datos de origen que la dotan de sentido: nombre del registro, título y tipo de la actividad. Así, alterar el registro o el acta también rompe la verificación, no solo alterar la evidencia.

`version_huella` permite cambiar el formato en el futuro sin invalidar las evidencias anteriores: la verificación usa la versión guardada.

### Verificación

Verificar es recalcular la huella desde los datos almacenados y compararla con `hash_sha256`. No se confía en un campo booleano guardado:

- El comprobante público (`GET /api/publico/evidencias/{id}`) devuelve `integra`.
- La vista administrativa lista cada firma con su huella y su integridad, y permite verificar una evidencia concreta.
- La función `application.evidencias.verificar` es reutilizable por el expediente de la Fase 6.

### Inmutabilidad

Disparadores de base que abortan `UPDATE` y `DELETE` sobre `evidencia_firma` (migración `0006`), igual que la auditoría. Una evidencia borrada no se puede recrear con la misma huella porque el identificador forma parte de la carga.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Agregar las columnas a `registro_publico` | Habría que hacer inmutable toda la tabla; su `CASCADE` desde la sesión choca con la evidencia y mezcla datos de presentación con pruebas. |
| Hashear solo los campos de la evidencia | Alterar el nombre o el título del acta no se detectaría. |
| Guardar un booleano "verificada" | No verifica nada: se puede poner en `true` sin recalcular. |
| Cadena de hashes (`hash_anterior`) | Aporta poco frente a la inmutabilidad por disparadores y exige serializar escrituras por establecimiento; se puede añadir en la Fase 6 si el expediente lo pide. |
| Firmar con clave privada (HMAC o asimétrica) | Requiere gestión de claves que nadie ha pedido; el alcance actual es evidencia interna, no firma legal (ADR-005). |

## Consecuencias

### Positivas

- La firma queda acreditada de forma comprobable: quién, cuándo, desde dónde y sobre qué acto.
- El comprobante público permite al firmante verificar su propia evidencia sin cuenta.
- Verificar es una operación de solo lectura: barata, repetible y auditable.

### Costos

- Duplica el RUN (registro y evidencia). Es deliberado: la evidencia debe sobrevivir a cambios del registro.
- La integridad depende de que la base tenga los disparadores; una migración futura que los elimine rompería la garantía.
- No hay cadena entre evidencias: el orden se reconstruye por `firmado_en` e identificador.
- Las firmas registradas **antes** de la migración `0006` no tienen evidencia y no se pueden backfillear sin recalcularlas in situ.

## Criterios de aceptación

- [x] Toda firma nueva crea una evidencia con hash SHA-256, timestamp UTC, IP, dispositivo, método y hash del token.
- [x] La evidencia es append-only por disparadores, no solo por convención de código.
- [x] La verificación detecta cambios en la evidencia, en el registro o en la actividad.
- [x] El texto de la pantalla de firma explica que es evidencia interna.
- [ ] El expediente exportado de la Fase 6 incluye la huella y permite verificarla.

## Pregunta abierta

Sigue vigente la pregunta de ADR-005: ¿algún establecimiento exige validez legal externa? Si la respuesta es sí, este ADR no alcanza y habrá que sustituirlo con un proveedor de firma electrónica avanzada.
