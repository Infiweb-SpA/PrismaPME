# ADR-003 — Identificadores UUIDv7

- **Estado:** Aceptada
- **Aprobada:** 2026-12-09 (por instrucción del responsable del proyecto)
- **Fecha:** 2026-12-09
- **Fase:** 0 · **Slice:** F0.1
- **Afecta:** todas las tablas, tokens públicos, enlaces de firma, exportaciones

## Contexto

Los identificadores aparecen en URLs, códigos QR y enlaces temporales que abre un apoderado o un alumno. Además el sistema puede operar en varios establecimientos y fusionar información de un sostenedor.

## Decisión

Claves primarias **UUIDv7 almacenadas como texto** (`TEXT`), generadas por la aplicación. Los UUIDv7 son ordenables por tiempo, lo que mantiene buena localidad de índice en SQLite.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Entero autoincremental | Filtra volumen de datos en URLs y QR, y dificulta fusionar datos entre instalaciones. |
| UUIDv4 | Aleatorio puro: fragmenta el índice y degrada escritura en SQLite. |
| ULID | Equivalente en la práctica; UUIDv7 tiene soporte más amplio y está estandarizado. |

## Consecuencias

### Positivas

- No se filtra información por identificador.
- Orden temporal sin columna extra.
- Los datos de una instalación se pueden importar en otra sin remapeo.

### Costos

- Ocupa más espacio que un entero y las claves foráneas son más pesadas en índice.
- Hay que generar los UUID en la aplicación, no en la base.

## Criterios de aceptación

- [ ] Todas las claves primarias son UUIDv7 en texto.
- [ ] Las claves foráneas respetan el mismo tipo.
- [ ] Existe una utilidad única de generación, testeada.
