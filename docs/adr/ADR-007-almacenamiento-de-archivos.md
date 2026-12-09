# ADR-007 — Almacenamiento de archivos abstraído local/S3

- **Estado:** Aceptada
- **Aprobada:** 2026-12-09 (por instrucción del responsable del proyecto)
- **Fecha:** 2026-12-09
- **Fase:** 0 · **Slice:** F0.1
- **Afecta:** F1.7 (evidencia), T3.2 (instrumentos), T4.1 (importaciones), T6.1 (repositorio) y T6.3 (expediente)

## Contexto

El sistema guarda archivos en los dos modos: actas firmadas, instrumentos, plantillas de importación, evidencias y expedientes. En on-premise el destino natural es una carpeta del equipo; en nube, un almacenamiento de objetos. El código de negocio no debe saber dónde vive el archivo.

## Decisión

Interfaz `FileStorage` con dos operaciones mínimas: `save(stream, meta) -> referencia` y `open(referencia) -> stream`.

Adaptadores: `LocalFileStorage` (ruta configurable, destino por defecto en on-premise) y `S3FileStorage` (compatible S3, usado en nube). La base de datos guarda la referencia, el tamaño, el tipo de contenido y el hash SHA-256, nunca el binario.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Guardar binarios como BLOB en SQLite | Hincha la base, encarece respaldos y degrada el rendimiento del archivo único. |
| Escribir directo a disco desde los casos de uso | Rompe el modo nube y hace imposible migrar de almacenamiento. |
| Solo S3 | Inviable en instalación on-premise sin internet. |

## Consecuencias

### Positivas

- El mismo caso de uso funciona en ambos modos.
- Los respaldos de base siguen siendo pequeños y rápidos.
- El hash permite verificar integridad de cada evidencia.

### Costos

- El respaldo debe incluir **dos** destinos: base de datos y archivos. Hay que documentarlo y probarlo.
- Un archivo borrado del almacenamiento deja una referencia huérfana; requiere verificación periódica.

## Criterios de aceptación

- [ ] `FileStorage` es la única vía de escritura de archivos en los casos de uso.
- [ ] El adaptador local se usa por defecto en on-premise.
- [ ] Todo archivo guardado tiene hash y tamaño verificables.
- [ ] El procedimiento de respaldo y restauración cubre archivos, no solo la base.
