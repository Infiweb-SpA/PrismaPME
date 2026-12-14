# ADR-005 — Firma como evidencia interna

- **Estado:** Propuesta — **requiere validación de negocio**
- **Fecha:** 2026-12-09
- **Fase:** 0 · **Slice:** F0.1
- **Afecta:** F1.6 (tres flujos públicos), T2.4 (actas), T5.4 (entrevistas), T6.3 (expediente)
- **Implementación técnica:** [ADR-012](ADR-012-evidencia-de-firma.md) (F1.7). La pregunta legal sigue abierta.

## Contexto

Tres flujos dependen de una firma: asistencia de alumnos en salidas, asistencia a reuniones de planes locales y toma de conocimiento de apoderados en entrevistas. El sistema no es un prestador de servicios de certificación y no hay requisito legal confirmado de firma electrónica avanzada.

## Decisión

La firma se registra como **evidencia interna**: hash SHA-256 del documento o acta, timestamp UTC, IP, identificador de dispositivo, método (`PANTALLA` o `ENLACE`), RUN del firmante y token utilizado.

El registro es append-only y se incorpora al expediente de cumplimiento como prueba de que la persona firmó, no como documento con validez legal externa.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Firma electrónica avanzada con proveedor certificado | Costo y complejidad altos; no hay requisito confirmado. Queda como requisito futuro. |
| Solo guardar un check "tomé conocimiento" | No resiste una auditoría: no prueba quién ni cuándo. |
| Guardar la imagen de la rúbrica sin metadatos | La imagen sola no acredita identidad ni momento. |

## Consecuencias

### Positivas

- Se puede construir ya, sin dependencia externa.
- Deja rastro verificable y encadenable al expediente.

### Costos

- No sirve como firma electrónica avanzada. Si el sostenedor la exige, será un requisito nuevo con proveedor externo.
- Hay que comunicarlo explícitamente al cliente para no generar expectativas legales.

## Criterios de aceptación

- [x] Toda firma genera un registro inmutable con los campos definidos.
- [ ] El expediente exportado incluye el hash y permite verificarlo.
- [x] Un mismo RUN no puede firmar dos veces el mismo acto.
- [x] El texto de la pantalla de firma deja claro el alcance de la evidencia.

## Pregunta abierta para negocio

¿Algún establecimiento requiere validez legal externa de la firma? Si la respuesta es sí, este ADR se sustituye antes de Fase 5.
