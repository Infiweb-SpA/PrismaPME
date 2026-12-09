# Plantilla de avance

Copiar a `docs/estado/bitacora/AAAA-MM-DD-HHMM-slug.md` o generar con `python scripts/nuevo_avance.py`.
No renombrar ni editar entradas ya commiteadas: si hay un error, se corrige con una entrada nueva.

```markdown
---
fecha: AAAA-MM-DD HH:MM
autor: nombre
agente: herramienta / modelo
fase: 0
slice: F0.1
tipo: documentacion
resumen: Una línea de menos de 120 caracteres
---

# <Título del avance>

## Objetivo

Qué se buscaba lograr y por qué ahora.

## Qué se hizo

- Cambio concreto 1.
- Cambio concreto 2.

## Archivos

- `ruta/archivo` — qué cambió.

## Decisiones

Decisiones tomadas durante el avance. Si son arquitectónicas, enlazar el ADR.
Si no hubo decisiones, escribir "Ninguna".

## Pendientes

Lo que queda abierto, con el slice o ADR que lo cubre.

## Verificación

Comando ejecutado y resultado. Si no aplica, explicar por qué.

## Siguiente paso

Slice o tarea concreta que debe tomar el próximo participante.
```

## Reglas

- `fecha` debe coincidir con la del nombre del archivo y con la de `ESTADO_ACTUAL.md`.
- `resumen` se usa para construir el índice; debe ser autoexplicativo.
- `slice` debe existir en el plan de ejecución, o ser `planificacion` / `transversal`.
- Una entrada por commit. Nunca se edita una entrada anterior.
