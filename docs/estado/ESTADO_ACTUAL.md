# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 0 en curso: planificación cerrada y los 10 ADR redactados, pendientes de aprobación. No hay código todavía.

## Fase actual

**Fase 0 — Fundaciones técnicas.** Slice en curso: **F0.1** (cerrar decisiones arquitectónicas).
Siguiente slice al aprobar F0.1: **F0.2** (esqueleto backend FastAPI).

## Últimos avances

1. `2026-12-09 14:45` — ADRs de Fase 0 redactados → `bitacora/2026-12-09-1445-adr-fase-0.md`
2. `2026-12-09 14:40` — Plan de ejecución por slices y backlog recortado → `bitacora/2026-12-09-1440-plan-de-ejecucion.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 0 | En curso: F0.1 redactado, en revisión |
| 1 — Identidad y alcance | 10 | 0 | No iniciada |
| 2 — Catálogo PME y planes locales | 5 | 0 | No iniciada |
| 3 — Talleres e instrumentos | 4 | 0 | No iniciada |
| 4 — Ingesta DIA y comparativas | 4 | 0 | No iniciada |
| 5 — Alertas y convivencia | 5 | 0 | No iniciada |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**F0.1 → aprobación de ADR-001 a ADR-010.** Es un paso humano: revisar cada ADR y cambiar `Estado: Propuesta` por `Estado: Aceptada` (o `Rechazada` con motivo). Los tres que requieren criterio de negocio son ADR-005, ADR-008 y ADR-010.

**Después:** F0.2 (esqueleto backend) según `plan_de_ejecucion_y_hitos.md` §2.

## Decisiones pendientes

Todas en `docs/adr/`, estado `Propuesta`:

| ADR | Tema | Requiere |
|---|---|---|
| ADR-001 | Alcance multi-establecimiento por fila | Validación técnica |
| ADR-002 | Año escolar como entidad propia | Validación técnica |
| ADR-003 | Identificadores UUIDv7 | Validación técnica |
| ADR-004 | JWT corto + refresh revocable | Validación técnica |
| ADR-005 | Firma como evidencia interna | **Negocio** |
| ADR-006 | Presupuesto en CLP entero | Validación técnica |
| ADR-007 | Almacenamiento abstraído local/S3 | Validación técnica |
| ADR-008 | Datos sensibles de menores | **Negocio y legal** |
| ADR-009 | SQLAlchemy agnóstico de dialecto | Validación técnica |
| ADR-010 | Escritores concurrentes esperados | **Negocio** |

## Bloqueos

- **F0.2 no puede empezar** hasta que ADR-001, ADR-002 y ADR-003 estén aceptados: definen el esquema de la primera migración.
- ADR-008 condiciona el modelo de datos de la Fase 5, no la Fase 0.
- ADR-010 puede cerrarse con datos provisionales y revisarse al iniciar Fase 1.

## Verificación

```powershell
python scripts/verificar_proyecto.py
```

Comprueba archivos obligatorios, secciones de este documento, formato y frescura de la bitácora, coherencia de IDs entre plan y backlog, integridad de los ADR y enlaces relativos.

Para validar el propio verificador:

```powershell
python scripts/verificar_proyecto.py --autoprueba
```

## Última actualización

`2026-12-09 14:45` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
