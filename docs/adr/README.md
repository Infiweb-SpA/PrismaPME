# Registro de decisiones arquitectónicas (ADR)

Una decisión por archivo, para que un agente lea solo la que necesita. Nunca se borra ni se renombra: se marca como `Sustituida` y se enlaza la nueva.

## Índice

| ID | Tema | Estado |
|---|---|---|
| [ADR-001](ADR-001-alcance-multi-establecimiento.md) | Alcance multi-establecimiento por fila | Propuesta |
| [ADR-002](ADR-002-anio-escolar.md) | Año escolar como entidad propia | Propuesta |
| [ADR-003](ADR-003-identificadores.md) | Identificadores UUIDv7 | Propuesta |
| [ADR-004](ADR-004-sesion-y-tokens.md) | Sesión: JWT corto + refresh revocable | Propuesta |
| [ADR-005](ADR-005-alcance-de-la-firma.md) | Firma como evidencia interna | Propuesta |
| [ADR-006](ADR-006-presupuesto.md) | Presupuesto en CLP entero | Propuesta |
| [ADR-007](ADR-007-almacenamiento-de-archivos.md) | Almacenamiento abstraído local/S3 | Propuesta |
| [ADR-008](ADR-008-datos-sensibles.md) | Datos sensibles de menores | Propuesta |
| [ADR-009](ADR-009-portabilidad-de-base-de-datos.md) | SQLAlchemy agnóstico de dialecto | Propuesta |
| [ADR-010](ADR-010-concurrencia.md) | Escritores concurrentes esperados | Propuesta |

## Estados

| Estado | Significado |
|---|---|
| `Propuesta` | Redactada, pendiente de aprobación. No se puede construir encima sin aceptarla. |
| `Aceptada` | Vigente y obligatoria. |
| `Rechazada` | Descartada; el motivo queda escrito en el archivo. |
| `Sustituida` | Reemplazada por otro ADR, que se enlaza. |

## Cómo aprobar

1. Leer el ADR.
2. Cambiar `- **Estado:** Propuesta` por `- **Estado:** Aceptada` (o `Rechazada`).
3. Si se rechaza, escribir el motivo bajo `## Consecuencias`.
4. Actualizar `docs/estado/ESTADO_ACTUAL.md`.
5. Crear la entrada de bitácora.

Un ADR aceptado solo se cambia con otro ADR que lo sustituya.
