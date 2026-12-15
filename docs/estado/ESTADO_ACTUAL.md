# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 5 en curso: configuración de reglas de alerta lista (T5.0) con permisos `alertas.*`. Sigue T5.1 (motor de reglas y alertas).

## Fase actual

**Fase 5 — Alertas, psicosocial, convivencia y entrevistas.** Último slice cerrado: **T5.0** (reglas de alerta).
Siguiente slice: **T5.1** (motor de reglas y alertas automáticas).

## Últimos avances

1. `2026-12-15 10:47` — Configuración de reglas de alerta por año con permisos `alertas.*` → `bitacora/2026-12-15-1047-configuracion-de-reglas-de-alerta-por-ano-con-permisos-alert.md`
2. `2026-12-15 10:15` — Motor de gráficas comparativas en React con filtros y exportación CSV → `bitacora/2026-12-15-1015-motor-de-graficas-comparativas-en-react-con-filtros-y-export.md`
3. `2026-12-15 09:45` — Comparativas estudiante, curso y nivel sobre DIA, Appoderado y talleres → `bitacora/2026-12-15-0945-comparativas-estudiante-curso-y-nivel-sobre-dia-appoderado-y.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 6 | Cerrada salvo F0.6 (sin verificar Docker) |
| 1 — Identidad y alcance | 10 | 10 | **Cerrada** el 2026-12-14 |
| 2 — Catálogo PME y planes locales | 7 | 7 | **Cerrada** el 2026-12-14 |
| 3 — Talleres e instrumentos | 4 | 4 | **Cerrada** el 2026-12-14 |
| 4 — Ingesta DIA y comparativas | 4 | 4 | **Cerrada** el 2026-12-15 |
| 5 — Alertas y convivencia | 5 | 1 | En curso: sigue T5.1 |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**T5.1 — Motor de reglas y alertas automáticas.** Evaluar las reglas activas del año (`TipoAlerta`, `OperadorAlerta`, umbral) contra Appoderado, hitos DIA y logro de talleres (convivencia cuando exista en T5.3), generando alertas con destinatario por rol, estado y sin duplicados por regla/período. Sugerencias del Manual de Buenas Prácticas Docentes condicionadas a conseguir su fuente propia. Después T5.2 (derivación psicosocial, condicionada por ADR-008), T5.3 (convivencia formativa) y T5.4 (libro digital de entrevistas con firma).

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
| `/talleres` | Sesión | Talleres y salidas por año vinculados a acciones PME, con enlace QR |
| `/instrumentos` | Sesión | Checklists y rúbricas versionadas por taller |
| `/evaluaciones` | Sesión | Evaluaciones por habilidades y `% de logro` |
| `/importaciones` | Sesión | Importador CSV/XLSX de Appoderado con plantillas y previsualización |
| `/dia` | Sesión | Hitos DIA por estudiante, puntaje global/indicadores y resumen por curso |
| `/comparativas` | Sesión | Gráficas comparativas estudiante, curso y nivel con filtros y exportación CSV |
| `/alertas` | Sesión | Reglas de alerta por año: tipo, operador, umbral, destinatario y activación |

## ⚠️ Al actualizar una base existente

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m prismapme.infrastructure.db.demo
```

Credenciales de demostración: `director@liceo.cl` / `demo1234`.
El proceso `demo` vuelve a sembrar el catálogo de roles/permisos de forma idempotente (necesario tras agregar permisos como `alertas.*`).

Las sesiones guardadas en `localStorage` de la versión anterior dejan de servir: cada persona inicia sesión una vez tras desplegar ADR-013.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90   # 341 pruebas, 93.21%
cd frontend; npm run test:coverage; npm run typecheck; npm run build; cd ..   # 72 pruebas, 85.04/78.45/82.03/84.97, umbrales OK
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

`2026-12-15 10:47` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
