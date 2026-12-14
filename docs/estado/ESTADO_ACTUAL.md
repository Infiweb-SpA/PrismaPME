# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 2 cerrada: catálogo de 58 estándares, nómina, acciones PME y planes locales con reuniones, acuerdos y asistencia por QR. Sigue la Fase 3 (talleres e instrumentos).

## Fase actual

**Fase 3 — Talleres, instrumentos y validación UTP.** Último slice cerrado: **T3.3** (validación UTP).
Siguiente slice: **T3.4** (asistencia QR y evaluación).

## Últimos avances

1. `2026-12-14 18:48` — Validación UTP con transiciones y trazabilidad de quién valida → `bitacora/2026-12-14-1848-validacion-utp-con-transiciones-y-trazabilidad-de-quien-vali.md`
2. `2026-12-14 15:39` — Instrumentos versionados con criterios y niveles inmutables fuera de borrador → `bitacora/2026-12-14-1539-instrumentos-versionados-checklists-y-rubricas-inmutables-fu.md`
3. `2026-12-14 15:28` — Talleres y salidas pedagógicas vinculados a acciones PME → `bitacora/2026-12-14-1528-talleres-y-salidas-pedagogicas-vinculados-a-acciones-pme.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 6 | Cerrada salvo F0.6 (sin verificar Docker) |
| 1 — Identidad y alcance | 10 | 10 | **Cerrada** el 2026-12-14 |
| 2 — Catálogo PME y planes locales | 7 | 7 | **Cerrada** el 2026-12-14 |
| 3 — Talleres e instrumentos | 4 | 3 | En curso: sigue T3.4 |
| 4 — Ingesta DIA y comparativas | 4 | 0 | No iniciada |
| 5 — Alertas y convivencia | 5 | 0 | No iniciada |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**T3.4 — asistencia y evaluación.** Registro de asistencia con check-in QR reutilizando F1.6/F1.7 y evaluación por habilidades usando la versión validada del instrumento, con cálculo automático de `% de logro`. Con esto cierra la Fase 3.

## Seguridad probada (F1.8, ADR-013)

- **Matriz RBAC parametrizada**: 5 roles × 11 endpoints, con la expectativa derivada del catálogo; un rol revocado pierde el acceso en el acto.
- **Sesión**: refresh vencido, rotado, reutilizado y revocado; token en el endpoint equivocado, con otro secreto o `type` incorrecto; usuario desactivado sin sesión.
- **Revocación inmediata**: el logout invalida el access presentado; el reuso y la desactivación cortan todos los access; reactivar no resucita tokens viejos.
- **Navegador**: refresh en cookie HttpOnly/SameSite=Lax, access solo en memoria; nada en `localStorage`.
- **Login**: bloqueo por cuenta, 20 intentos por minuto por IP y verificación ficticia de tiempo constante.
- **E2E de los tres flujos** (salida, reunión y entrevista): crear, firmar, verificar comprobantes y cerrar; un RUN firma una sola vez.
- **Poda**: `scripts/limpiar_tokens.py` para cron diario.
- **Cobertura mínima en CI**: 90% backend (ramas) y 80/70/78/80 en frontend.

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
| `/cursos` | Sesión | Cursos por año escolar |
| `/estudiantes` | Sesión | Nómina de estudiantes por año y curso |
| `/apoderados` | Sesión | Apoderados y sus vínculos con estudiantes |
| `/pme` | Sesión | Catálogo de 58 estándares y selección anual del PME |
| `/acciones` | Sesión | Acciones PME por año con meta, plazos y presupuesto |
| `/planes` | Sesión | Planes locales, reuniones, acuerdos y asistencia QR |
| `/talleres` | Sesión | Talleres y salidas por año vinculados a acciones PME |
| `/instrumentos` | Sesión | Checklists y rúbricas versionadas por taller |

## ⚠️ Al actualizar una base existente

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m prismapme.infrastructure.db.demo
```

Credenciales de demostración: `director@liceo.cl` / `demo1234`.

Las sesiones guardadas en `localStorage` de la versión anterior dejan de servir: cada persona inicia sesión una vez tras desplegar ADR-013.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90   # 295 pruebas, 92.38%
cd frontend; npm run test:coverage; npm run typecheck; npm run build; cd ..   # 57 pruebas, umbrales OK
python scripts/verificar_proyecto.py
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

## Decisiones pendientes

| ADR | Tema | Requiere |
|---|---|---|
| ADR-005 | Alcance legal de la firma | **Negocio** |
| ADR-008 | Datos sensibles de menores | **Negocio y legal** |

Aceptadas: ADR-001 a ADR-004, ADR-006, ADR-007, ADR-009, ADR-010 (SQLite definitivo), ADR-011 (enlaces públicos), ADR-012 (evidencia de firma), ADR-013 (revocación y cookies) y ADR-014 (catálogo de estándares).

## Bloqueos

| Pendiente | Motivo / cuándo |
|---|---|
| **F0.6 Docker** | No hay Docker instalado. Escrito, sin verificar |
| **ADR-005 firma legal** | Decisión de negocio, no técnica |
| **ADR-008 datos de menores** | Decisión legal; condiciona el modelo de Fase 5 |
| **RUN sin validar contra nómina** | La nómina existe (T2.0); falta conectar la validación en la firma pública (F1.6) |
| **Firmas previas sin evidencia** | Las anteriores a la migración 0006 no se backfillean |
| **Auditoría sin retención** | Crece indefinidamente; definir política con ADR-008 |
| **Sin recuperar/cambiar clave** | La clave la fija el administrador |
| **Limitador en memoria** | Con varias instancias habría que compartirlo |
| **CSRF si hay API cruzada** | Hoy SameSite=Lax y mismo origen bastan; agregar token si cambia |
| **Manual de Buenas Prácticas Docentes** | Se menciona en el backlog pero no está en el PDF oficial; requiere fuente propia |

## Última actualización

`2026-12-14 18:48` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
