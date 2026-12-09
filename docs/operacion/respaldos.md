# Respaldo y restauración

> Aplica a la base **SQLite** (ADR-010). Procedimiento operativo de F0.7.

## Principio

Un respaldo sin verificación no es un respaldo. Todo respaldo se crea con la API de respaldo de SQLite (no copiando el archivo), se le calcula SHA-256 y se le corre `PRAGMA integrity_check`. Antes de restaurar se vuelven a validar ambas cosas.

## Respaldo

```powershell
.\.venv\Scripts\python.exe scripts\respaldar.py
```

Opciones:

| Opción | Por defecto | Uso |
|---|---|---|
| `--url` | `PRISMAPME_DATABASE_URL` | Base a respaldar |
| `--destino` | `respaldos` | Carpeta de destino |
| `--conservar` | `14` | Cuántos respaldos mantener (`0` borra los anteriores) |

Resultado:

```
Respaldos\prismapme-20261209-153000.sqlite3
Respaldos\prismapme-20261209-153000.sqlite3.sha256
```

El respaldo se puede tomar **con la API corriendo**: la copia es consistente aunque haya escrituras en curso.

## Verificación

```powershell
.\.venv\Scripts\python.exe scripts\restaurar.py respaldos\prismapme-20261209-153000.sqlite3 --destino temp\verificacion.sqlite3
```

Si el checksum o la integridad fallan, el comando termina con código 1 y no escribe nada.

## Restauración

1. Detén la API.
2. (Opcional pero recomendado) Respalda la base actual antes de sobrescribir:

   ```powershell
   .\.venv\Scripts\python.exe scripts\respaldar.py --destino respaldos\pre-restauracion
   ```

3. Restaura:

   ```powershell
   .\.venv\Scripts\python.exe scripts\restaurar.py respaldos\prismapme-20261209-153000.sqlite3 --forzar
   ```

   Sin `--forzar` el comando se niega a sobrescribir una base existente.

4. Arranca la API y verifica `/health` y un dato conocido.

## Programación

**Windows (Programador de tareas):** tarea diaria a las 23:00 que ejecute:

```powershell
powershell -NoProfile -Command "cd C:\ruta\PrismaPME; .\.venv\Scripts\python.exe scripts\respaldar.py --conservar 30"
```

**Linux (cron):** `0 23 * * * cd /ruta/PrismaPME && .venv/bin/python scripts/respaldar.py --conservar 30`

Copia los respaldos fuera del equipo (otro disco o almacenamiento externo). Un respaldo en el mismo disco que la base no protege de una falla de disco.

## Prueba de restauración

No basta con que el script exista: hay que restaurar de verdad. Una vez al mes, en una carpeta limpia:

```powershell
.\.venv\Scripts\python.exe scripts\restaurar.py respaldos\<el-mas-reciente>.sqlite3 --destino pruebas\restauracion.sqlite3
.\.venv\Scripts\python.exe -m pytest tests\test_respaldos.py -v
```

La suite automática (`tests/test_respaldos.py`) cubre: respaldo verificado, restauración en carpeta limpia, rechazo de sobrescritura sin `--forzar`, limpieza de `-wal` huérfano, checksum alterado, archivo corrupto y poda por retención. Corre en cada push dentro del CI.

## Límites conocidos

- **Solo la base de datos.** Los archivos de evidencia (actas, PDF, instrumentos) viven en el almacenamiento descrito en ADR-007 y se incorporan al procedimiento en la Fase 6. Si usas almacenamiento local, respalda también esa carpeta.
- **No hay respaldo incremental.** Cada respaldo es una copia completa; con retención de 14 días el espacio es acotado pero crece con la base.
- **No hay cifrado del respaldo.** Si el respaldo sale del establecimiento, cifra el medio de destino.
