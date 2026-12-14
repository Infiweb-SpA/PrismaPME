---
fecha: 2026-12-14 11:46
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 1
slice: F1.6
tipo: feature
resumen: Accesos publicos reutilizables con QR y reintento de escritura
---

# Accesos públicos reutilizables con QR y reintento de escritura

## Objetivo

Ejecutar F1.6: que alumnos y apoderados sin cuenta puedan firmar asistencia mediante un enlace o QR, y que una ráfaga de firmas no pierda datos en SQLite.

## Qué se hizo

- **ADR-011**: se aclaró el modelo de vigencia. El enlace es **reutilizable** y vence en una hora fija (**absoluta**), no por inactividad. Por defecto 30 minutos, configurable hasta 8 horas, con cierre manual.
- Tablas `sesion_publica` y `registro_publico` (migración `0005`). El token en claro se devuelve **una sola vez**; en base solo queda su SHA-256.
- Tres tipos sobre el mismo mecanismo: `SALIDA`, `REUNION`, `ENTREVISTA`.
- **Un RUN por actividad**: la restricción única en base impide firmar dos veces.
- Endpoints públicos sin autenticación: `GET /api/publico/{token}` y `POST /api/publico/{token}/registros`, con **30 solicitudes por minuto por IP y enlace**.
- Endpoints de administración: crear, listar, cerrar y ver registros, con permisos `accesos.administrar` / `accesos.leer`.
- **Revocación** mediante cierre: el enlace deja de aceptar registros al instante.
- **ADR-010 implementado**: `en_transaccion` reintenta la transacción completa con espera exponencial ante `database is locked`. Se midió con **40 firmas simultáneas y 8 escritores en paralelo**: las 40 se guardan.
- Pantalla `/accesos` con alta, QR (cliente), enlace copiable, lista con estado y registros en vivo. Pantalla pública `/p/:token` para firmar.
- **19 pruebas nuevas de backend** (144 en total) y **6 de frontend** (31 en total).

## Archivos

- `src/prismapme/domain/accesos/__init__.py` — `TipoAcceso`.
- `src/prismapme/infrastructure/db/models/accesos.py`, `migrations/versions/0005_accesos_publicos.py`.
- `src/prismapme/application/accesos.py`.
- `src/prismapme/infrastructure/db/escritura.py`.
- `src/prismapme/interfaces/api/routes/{accesos,publico}.py`, `limites.py`, `router.py`.
- `frontend/src/features/accesos/{api.ts, PaginaAccesos.tsx, PaginaPublica.tsx}` y sus pruebas.
- `docs/adr/ADR-011-accesos-publicos.md`, `ADR-010` actualizado.
- `tests/test_accesos_api.py`, `tests/test_escritura.py`.

## Decisiones

- **Reutilizable, no de un solo uso**: un QR por actividad. Un token por alumno sería inviable en una salida real.
- **Vencimiento absoluto**: 30 min por defecto, configurable. El vencimiento por inactividad confunde al docente que abre el QR y los alumnos firman 40 minutos después.
- **El token no se puede recuperar**: se muestra una vez al crear. Si se pierde, se crea otro enlace.
- **Reintento de transacción, no de sentencia**: tras un `locked` la sesión queda inutilizable hasta el rollback.
- **Sin cola en memoria**: perdería firmas si el proceso se cae y la medición no la exige.
- **Límite por proceso**: si algún día hay varias instancias, habrá que moverlo a un almacén compartido.
- **La tabla de auditoría no crece con cada firma**: los registros públicos ya son la evidencia y viven en su propia tabla.

## Pendientes

- **F1.7**: evidencia de firma (hash SHA-256, timestamp, IP, dispositivo y hash del documento).
- **F1.8**: suite de seguridad (matriz RBAC parametrizada, tokens expirados/reutilizados).
- Validar el RUN contra la nómina del curso (requiere Fase 2).
- El enlace de entrevista no tiene PIN adicional; mismo mecanismo que la asistencia.
- Sin notificación al responsable cuando alguien firma.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest        # 144 passed
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy          # 56 archivos
cd frontend; npm run test                   # 31 passed
npm run typecheck; npm run build
```

Prueba contra el servidor real:

| Caso | Resultado |
|---|---|
| Crear enlace | 201 con token de 64 caracteres y vencimiento a 30 min |
| Abrir el enlace | 200 con título, tipo y establecimiento |
| Firma de un alumno | 201 |
| Mismo RUN otra vez | **409** |
| Segundo alumno con el mismo enlace | 201 |
| Registros en la vista de administración | 2 |
| Tras cerrar el enlace | **409** |

Prueba de ráfaga (ADR-010): 40 firmas simultáneas, 8 hilos, 40 registros guardados.

## Siguiente paso

F1.7 — evidencia de firma: hash SHA-256 del acta, timestamp UTC, IP, dispositivo y método, reutilizable por los tres flujos y por el expediente de la Fase 6.
