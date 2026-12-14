---
fecha: 2026-12-14 12:01
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 1
slice: F1.7
tipo: feature
resumen: Evidencia de firma con huella SHA-256 append-only
---

# Evidencia de firma con huella SHA-256 append-only

## Objetivo

Ejecutar F1.7: que **toda firma deje evidencia verificable** —hash SHA-256, timestamp UTC, IP, dispositivo, método y token usado— reutilizable por los tres flujos públicos y por el expediente de la Fase 6, sin prometer validez legal externa (ADR-005).

## Qué se hizo

- **ADR-012** documenta el mecanismo: tabla separada, huella canónica y verificación por recálculo. ADR-005 queda marcado con su implementación técnica y mantiene abierta la pregunta legal.
- Tabla `evidencia_firma` (migración `0006`) con huella, versión de huella, timestamp UTC, IP, dispositivo, método, RUN, hash del token y vínculos a registro, sesión, establecimiento y año.
- **Append-only real**: disparadores que abortan `UPDATE` y `DELETE`, igual que la auditoría. No depende de que el código se porte bien.
- **Huella canónica v1**: JSON con claves ordenadas y UTF-8 que incluye los campos de la evidencia **y** los datos de origen (nombre del registro, título y tipo de la actividad). Alterar cualquiera de las tres filas rompe la verificación.
- La firma y su evidencia se crean **en la misma transacción**: si el RUN está repetido (409), no queda evidencia huérfana.
- El token solo se guarda como **SHA-256**; el token en claro nunca llega a la evidencia.
- Método `PANTALLA` / `ENLACE`: el flujo público emite `ENLACE`; `PANTALLA` queda listo para los flujos presenciales de Fase 2 y 5.
- **Comprobante público** `GET /api/publico/evidencias/{id}`: recalcula la huella y devuelve `integra`. Se abre por identificador del comprobante, no por RUN, y no expone nombre ni IP.
- **Vista administrativa**: el listado de registros incluye la evidencia y `GET .../accesos/{id}/evidencias` la lista completa; `GET .../evidencias/{id}` verifica una evidencia con alcance por establecimiento (404 si es de otro).
- El texto de alcance (ADR-005) viaja en la actividad y se muestra antes de firmar; tras firmar se muestra un **comprobante** con identificador, huella y hora.
- En `/accesos` cada registro muestra su huella y una insignia **Íntegra / Alterada**.

## Archivos

- `src/prismapme/domain/firmas/{__init__,huella}.py` — método de firma, texto de alcance y huella canónica.
- `src/prismapme/infrastructure/db/models/firmas.py` — `EvidenciaFirma`.
- `migrations/versions/0006_evidencia_firma.py` — tabla, índices y disparadores.
- `src/prismapme/infrastructure/db/inmutabilidad.py` — disparadores de ambas tablas append-only.
- `src/prismapme/application/evidencias.py` — creación, verificación y listados.
- `src/prismapme/application/accesos.py` — firma y evidencia en una transacción.
- `src/prismapme/interfaces/api/routes/{publico,accesos}.py`, `limites.py` — comprobante y vistas administrativas.
- `frontend/src/features/accesos/{api.ts,PaginaPublica.tsx,PaginaAccesos.tsx}` y `estilos.css`.
- `tests/test_evidencias_api.py`, `tests/test_huella_firma.py`, `tests/conftest.py`.
- `docs/adr/ADR-012-evidencia-de-firma.md`, `ADR-005`, `docs/adr/README.md`, plan, backlog y estado.

## Decisiones

- **Tabla separada**, no columnas en `registro_publico`: permite inmutabilidad sin chocar con el `CASCADE` de la sesión y separa la prueba de los datos de presentación.
- **Verificación por recálculo**, no un booleano guardado: un campo «verificada» se puede poner en `true` sin comprobar nada.
- **La huella cubre datos de origen**: si solo cubriera la evidencia, cambiar el nombre o el título del acta no se detectaría.
- **Sin cadena de hashes** en este slice: la inmutabilidad por disparadores ya impide reescribir; una cadena exigiría serializar escrituras por establecimiento. Queda como opción para el expediente de la Fase 6.
- **Se reutiliza por caso de uso** (`application.evidencias.crear/verificar`): los flujos de Fase 2 y 5 llaman a la misma función con `metodo=PANTALLA`.
- **El límite público pasa a ser por IP y ruta** (antes por IP y token): así el mismo limitador cubre el comprobante sin exigir el token como parámetro.

## Pendientes

- **F1.8**: suite de seguridad (matriz RBAC parametrizada, tokens expirados/reutilizados/revocados y e2e de los tres flujos).
- Las firmas anteriores a la migración `0006` no tienen evidencia y no se backfillean; hoy no hay datos de producción previos.
- El expediente de la Fase 6 debe incluir la huella y ofrecer la verificación (criterio abierto de ADR-005).
- La pregunta legal de ADR-005 sigue abierta: si se exige firma avanzada, el ADR-012 se sustituye.
- El comprobante público muestra el RUN a quien tenga el identificador; no es adivinable (UUIDv7), pero conviene revisarlo con ADR-008 (datos sensibles).

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q        # 165 passed (21 nuevas)
.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 60 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
cd frontend; npm run test                      # 32 passed
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

Migración reversible: `upgrade head → downgrade base → upgrade head`, con `alembic check` limpio.

Prueba contra el servidor real (base temporal y `demo`):

| Caso | Resultado |
|---|---|
| Crear enlace | 201 |
| Firmar con el enlace | 201 con evidencia de 64 caracteres hexadecimales |
| Consultar el comprobante público | 200 con `integra = true` y el RUN firmado |
| Listado administrativo de registros | Evidencia anidada con `integra = true` |
| Manipular el nombre en base | El comprobante pasa a `integra = false` |
| Intentar `UPDATE`/`DELETE` de la evidencia | Abortado por el disparador |

## Siguiente paso

F1.8 — suite de seguridad: matriz RBAC parametrizada, tokens expirados, reutilizados y revocados, y e2e de los tres flujos públicos reutilizando la evidencia de F1.7.
