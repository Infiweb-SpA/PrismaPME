---
fecha: 2026-12-09 15:36
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 0
slice: F0.7
tipo: infraestructura
resumen: Respaldos verificados con prueba de restauracion
---

# Respaldos verificados con prueba de restauración

## Objetivo

Ejecutar F0.7: que la base del establecimiento se pueda respaldar sin detener la API, verificar que el respaldo sirve, y restaurarlo en una carpeta limpia con los datos intactos. Además se dejaron escritos los artefactos de F0.6, que no se pudieron verificar.

## Qué se hizo

- **F0.6 escrito, no verificado**: `deploy/Dockerfile.api` (migra, siembra y arranca), `deploy/Dockerfile.web` (build de Vite servido por nginx con proxy a la API), `deploy/nginx.conf`, `compose.yaml` y `.dockerignore`. No se ejecutó `docker compose up`: Docker no está instalado.
- `db/respaldos.py`: respaldo en caliente con la API de respaldo de SQLite, checksum SHA-256, verificación de integridad, poda por retención y restauración atómica con limpieza de `-wal`/`-shm` huérfanos.
- `scripts/respaldar.py` y `scripts/restaurar.py`: interfaz de operación.
- `db/demo.py`: datos de demostración idempotentes (establecimiento y año escolar) que el contenedor ejecuta al arrancar.
- `docs/operacion/respaldos.md`: procedimiento completo con programación en Windows y cron, verificación y límites.
- 12 pruebas nuevas (38 en total): respaldo, restauración en carpeta limpia, rechazo de sobrescritura, limpieza de WAL, checksum alterado, archivo corrupto, poda, URL no SQLite y semilla idempotente.

## Archivos

- `deploy/Dockerfile.api`, `deploy/Dockerfile.web`, `deploy/nginx.conf`, `compose.yaml`, `.dockerignore`.
- `src/prismapme/infrastructure/db/respaldos.py`, `demo.py`.
- `scripts/respaldar.py`, `scripts/restaurar.py`.
- `tests/test_respaldos.py`, `tests/test_demo.py`.
- `docs/operacion/respaldos.md`.
- `scripts/verificar_proyecto.py` — los scripts y el documento operativo pasan a ser obligatorios.
- `.gitignore`, `AGENTS.md`, plan y backlog.

## Decisiones

- **`sqlite3.Connection.backup()` en vez de copiar el archivo**: copiar un `.sqlite3` con WAL activo produce una imagen inconsistente. La API de respaldo serializa correctamente aunque haya escrituras.
- **Checksum obligatorio**: sin `.sha256` la restauración se rechaza. Un respaldo sin verificar es peor que no tener respaldo, porque da falsa confianza.
- **`--forzar` explícito**: restaurar sobrescribe datos; no puede ser el comportamiento por defecto.
- **Limpiar `-wal` y `-shm` antes de reemplazar**: un WAL viejo junto a una base nueva produce lecturas corruptas que parecen un problema de integridad.
- **`contextlib.closing`**: en Windows el archivo queda bloqueado si la conexión de `sqlite3` no se cierra; el primer intento de la suite falló por eso y quedó corregido.
- **La semilla es idempotente y no crea esquema**: el esquema es responsabilidad exclusiva de Alembic.

## Pendientes

- **Verificar F0.6** en una máquina con Docker: `docker compose up --build` y comprobar `http://127.0.0.1:8080/health`.
- Los archivos de evidencia (ADR-007) no entran en este respaldo; se incorporan en la Fase 6. Está documentado como límite.
- Respaldo incremental y cifrado del respaldo: fuera de alcance de F0.7.
- La prueba de carga de escritura (ADR-010) sigue pendiente antes de F1.6.

## Verificación

Suite completa:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Resultado: 38 pruebas en verde.

Prueba manual del ciclo completo, con base real y datos sembrados:

```powershell
$env:PRISMAPME_DATABASE_URL='sqlite:///./prueba_drill/prismapme.sqlite3'
python -m alembic upgrade head
python -m prismapme.infrastructure.db.demo
python scripts/respaldar.py --destino prueba_drill\respaldos
python scripts/restaurar.py <respaldo> --destino prueba_drill\restaurada\prismapme.sqlite3
python scripts/restaurar.py <respaldo> --destino prueba_drill\restaurada\prismapme.sqlite3   # sin --forzar
```

Resultado observado:

- Respaldo de 40 KiB con tablas `alembic_version`, `anio_escolar` y `establecimiento`, checksum `c798ac7f…`.
- Restauración en carpeta limpia correcta.
- Segunda restauración sin `--forzar`: error y código de salida 1, sin tocar el archivo existente.
- Datos idénticos en origen y restaurado: `establecimientos=['Liceo de Demostración']`, `anios=['2026:ACTIVO']`, `integrity_check = ok`.

## Siguiente paso

**Fase 0 cerrada salvo F0.6.** Antes de entrar a la Fase 1 conviene resolver ADR-005 y ADR-008 (negocio y legal), porque condicionan el modelo de datos de la Fase 5, y decidir el umbral de cobertura al iniciar F1.1.
