# ADR-011 — Enlaces públicos reutilizables con vencimiento absoluto

- **Estado:** Aceptada
- **Aprobada:** 2026-12-14 (decisión del responsable del proyecto)
- **Fecha:** 2026-12-14
- **Fase:** 1 · **Slice:** F1.6
- **Afecta:** salidas pedagógicas, reuniones de planes locales y entrevistas con apoderados

## Contexto

Tres flujos los usa gente **sin cuenta**: alumnos marcando asistencia en una salida, asistentes firmando un acta de reunión y apoderados firmando una entrevista. Necesitan un enlace o QR abierto por un responsable, sin crear usuarios.

Hay dos formas de limitar su vigencia y la elección cambia la experiencia:

| Modelo | Comportamiento |
|---|---|
| **TTL absoluto** | El enlace muere a una hora fija, se use o no. |
| **Por inactividad** | Se cierra tras N minutos sin uso; cada firma reinicia el reloj. |

## Decisión

**Enlace reutilizable, con vencimiento absoluto, configurable y cierre manual.**

- Un enlace sirve para **muchas personas**: cada firma no lo consume.
- Vence a una hora fija: **30 minutos por defecto**, configurable entre 1 y 480 minutos (una salida de día completo).
- El responsable puede **cerrarlo antes**; desde ese momento deja de aceptar registros.
- **No hay vencimiento por inactividad.**

Cada persona se identifica con su RUN; un mismo RUN no puede firmar dos veces la misma actividad (restricción en base).

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Token de un solo uso por persona | Obligaría a generar un QR por alumno. Inviable en una salida. |
| Vencimiento por inactividad | Confunde al docente: abre el QR a las 9:00 y los alumnos firman a las 9:40. El enlace se habría cerrado solo. |
| Sin vencimiento | Un enlace filtrado queda abierto para siempre. |
| Sesión con cookie por dispositivo | Agrega estado en el servidor y complica el caso de un tablet compartido. |

## Consecuencias

### Positivas

- Un solo QR por actividad, se puede imprimir o proyectar.
- El docente controla el cierre y ve los registros en vivo.
- El token no se guarda en claro: si se pierde, no hay forma de recuperarlo (se crea otro).

### Costos

- Si se filtra el enlace dentro de su ventana, alguien podría firmar por otro. Se mitiga con el control del responsable sobre el QR y la ventana corta.
- No hay validación de que el RUN pertenezca al curso de la actividad; requiere la nómina de Fase 2.

## Criterios de aceptación

- [x] El enlace funciona para varias personas dentro de su ventana.
- [x] Un RUN no puede registrar dos veces la misma actividad.
- [x] El enlace deja de servir al vencer y al cerrarse manualmente.
- [x] El token en claro se devuelve solo al crear el enlace.
- [x] Los endpoints públicos tienen límite de solicitudes por IP.
- [ ] Validar el RUN contra la nómina del curso (requiere Fase 2).

## Pregunta abierta para negocio

¿Conviene que el enlace de entrevista sea distintos del de asistencia, con un PIN adicional para el apoderado? Hoy comparten el mismo mecanismo.
