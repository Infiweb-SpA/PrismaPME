# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 1 casi cerrada: sesión, roles, auditoría, administración, accesos públicos con QR y evidencia de firma verificable funcionando. Solo falta la suite de seguridad.

## Fase actual

**Fase 1 — Identidad y alcance.** Último slice cerrado: **F1.7** (evidencia de firma).
Siguiente slice: **F1.8** (suite de seguridad).

## Últimos avances

1. `2026-12-14 12:11` — Verificación masiva de evidencias y comprobante público → `bitacora/2026-12-14-1211-verificacion-masiva-de-evidencias-y-comprobante-publico.md`
2. `2026-12-14 12:01` — Evidencia de firma con huella SHA-256 append-only → `bitacora/2026-12-14-1201-evidencia-de-firma-con-huella-sha-256-append-only.md`
3. `2026-12-14 11:46` — Accesos públicos reutilizables con QR y reintento de escritura → `bitacora/2026-12-14-1146-accesos-publicos.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 6 | Cerrada salvo F0.6 (sin verificar Docker) |
| 1 — Identidad y alcance | 10 | 7 | En curso: sigue F1.8 |
| 2 — Catálogo PME y planes locales | 5 | 0 | No iniciada |
| 3 — Talleres e instrumentos | 4 | 0 | No iniciada |
| 4 — Ingesta DIA y comparativas | 4 | 0 | No iniciada |
| 5 — Alertas y convivencia | 5 | 0 | No iniciada |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**F1.8 — suite de seguridad.** Matriz RBAC parametrizada, tokens expirados, reutilizados y revocados, y e2e de los tres flujos públicos reutilizando la evidencia de F1.7. Cierra la Fase 1.

## Accesos públicos (ADR-011)

- Enlace **reutilizable**: un QR por actividad, muchas personas firman.
- **Vencimiento absoluto**, 30 minutos por defecto, configurable hasta 8 horas, con **cierre manual**.
- No se cierra por inactividad.
- Un RUN no puede firmar dos veces la misma actividad.
- El token se muestra **una sola vez**; en base solo queda su hash.
- 30 solicitudes por minuto por IP y enlace.

## Evidencia de firma (ADR-005 y ADR-012)

- Cada firma crea un registro **append-only** con huella **SHA-256**, timestamp UTC, IP, dispositivo, método y hash del token.
- La huella cubre también el registro y el acto: si algo se altera, la verificación falla.
- Comprobante público en `/api/publico/evidencias/{id}`; la vista `/accesos` muestra la huella y si sigue **íntegra**.
- La ruta pública `/v/{id}` muestra el comprobante y su verificación; `scripts/verificar_evidencias.py` audita todas las evidencias en lote.
- Texto de alcance visible al firmar: es evidencia interna, no firma electrónica avanzada.

## Pantallas

| Ruta | Acceso | Qué hace |
|---|---|---|
| `/login` | Público | Sesión real |
| `/p/:token` | **Público** | Firmar asistencia desde un enlace o QR |
| `/v/:evidenciaId` | **Público** | Verificar un comprobante de firma |
| `/` | Sesión | Estado de la API |
| `/establecimientos` | Sesión | Altas, años y activación |
| `/usuarios` | Sesión | Cuentas, activar/desactivar y roles |
| `/accesos` | Sesión | Crear enlaces, QR, registros y cierre |

## ⚠️ Al actualizar una base existente

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m prismapme.infrastructure.db.demo
```

Credenciales de demostración: `director@liceo.cl` / `demo1234`.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest            # 169 pruebas
cd frontend; npm run test; npm run typecheck; npm run build; cd ..   # 34 pruebas
python scripts/verificar_proyecto.py
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

## Decisiones pendientes

| ADR | Tema | Requiere |
|---|---|---|
| ADR-005 | Alcance legal de la firma | **Negocio** |
| ADR-008 | Datos sensibles de menores | **Negocio y legal** |

Aceptadas: ADR-001 a ADR-004, ADR-006, ADR-007, ADR-009, ADR-010 (SQLite definitivo), ADR-011 (enlaces públicos) y ADR-012 (evidencia de firma).

## Bloqueos

| Pendiente | Motivo / cuándo |
|---|---|
| **F0.6 Docker** | No hay Docker instalado. Escrito, sin verificar |
| **ADR-005 firma legal** | Decisión de negocio, no técnica |
| **ADR-008 datos de menores** | Decisión legal; condiciona el modelo de Fase 5 |
| **RUN sin validar contra nómina** | Requiere el CRUD de estudiantes (Fase 2) |
| **Firmas previas sin evidencia** | Las anteriores a la migración 0006 no se backfillean |
| **Auditoría sin retención** | Crece indefinidamente; definir política con ADR-008 |
| **Sin recuperar/cambiar clave** | La clave la fija el administrador |
| **Tokens en `localStorage`** | Un XSS podría leerlos; revisar con CSP |
| **Limitador en memoria** | Con varias instancias habría que compartirlo |
| **Cobertura mínima** | Sin umbral acordado |

## Última actualización

`2026-12-14 12:11` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
