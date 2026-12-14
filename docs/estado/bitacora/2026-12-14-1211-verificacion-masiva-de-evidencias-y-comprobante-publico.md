---
fecha: 2026-12-14 12:11
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 1
slice: transversal
tipo: refactor
resumen: Verificacion masiva de evidencias y comprobante publico
---

# Verificación masiva de evidencias y comprobante público

## Objetivo

Aplicar las cinco mejoras acordadas al cerrar F1.7: probar la firma presencial (`PANTALLA`), verificar evidencias en lote, ofrecer un comprobante público navegable, copiar la huella desde la vista administrativa y contar con un script de auditoría de integridad.

## Qué se hizo

- **Firma presencial**: `accesos.registrar_presencial` reutiliza el mismo registro y evidencia que el enlace, con `metodo=PANTALLA`, alcance por establecimiento y validación de cierre/vencimiento compartida con el flujo público.
- **Verificación en lote**: `evidencias._verificar_en_lote` resuelve registros y actividades con dos consultas `IN`, en vez de dos consultas por firma. La usan el listado administrativo, el listado de evidencias y el nuevo `listar_todas`.
- **Script de auditoría** `scripts/verificar_evidencias.py`: revisa todas las evidencias (o filtra por establecimiento o actividad), muestra las alteradas y devuelve código 1 si hay alguna. Documentado en `AGENTS.md`.
- **Comprobante público navegable**: nueva ruta `/v/:evidenciaId` que muestra actividad, RUN, hora, huella completa y si sigue íntegra. El comprobante posterior a la firma enlaza a ella.
- **Copiar huella**: botón en la tabla de registros de `/accesos` que copia el hash completo al portapapeles.
- **4 pruebas de backend** nuevas (169 en total) y **2 de frontend** más la extensión de dos existentes (34 en total).

## Archivos

- `src/prismapme/application/accesos.py` — `registrar_presencial` y validación compartida.
- `src/prismapme/application/evidencias.py` — verificación en lote y `listar_todas`.
- `scripts/verificar_evidencias.py` — auditoría de integridad.
- `AGENTS.md` — comando del script.
- `frontend/src/features/accesos/PaginaVerificacion.tsx` y su prueba.
- `frontend/src/features/accesos/{api.ts,PaginaPublica.tsx,PaginaAccesos.tsx}` y pruebas.
- `frontend/src/App.tsx` — ruta pública `/v/:evidenciaId`.
- `tests/test_evidencias_api.py` — presencial, cierre, lote y alteración masiva.

## Decisiones

- **La firma presencial no usa token**: se resuelve por establecimiento y actividad, porque el responsable ya opera la sesión autenticada. La evidencia queda como `PANTALLA` para distinguirla del enlace.
- **Verificación en lote con dos consultas**: el N+1 anterior era aceptable con una firma, no con cursos completos.
- **La página `/v` se abre por identificador**, no por RUN, y no muestra IP ni dispositivo: el comprobante prueba la firma sin exponer metadatos del dispositivo.
- **El script no modifica nada**: solo lee y devuelve código de salida, para revisión manual o cron.

## Pendientes

- **F1.8**: suite de seguridad y cierre de la Fase 1.
- La función de firma presencial aún no tiene pantalla ni endpoint; los flujos de Fase 2 y 5 la consumirán.
- El script revisa hasta 1000 evidencias por ejecución; si la base crece, conviene paginar o filtrar por año.
- Sigue abierta la pregunta legal de ADR-005 y la revisión de datos sensibles de ADR-008.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q        # 169 passed
.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 60 archivos, sin errores
cd frontend; npm run test                      # 34 passed
npm run typecheck; npm run build
python scripts/verificar_proyecto.py           # OK (0 avisos)
```

Prueba del script contra una base temporal con una firma real:

| Estado de la base | Salida | Código |
|---|---|---|
| Sin manipular | `Evidencias revisadas: 1`, `Alteradas: 0` | 0 |
| Nombre del registro cambiado | `Alteradas: 1` con el id y la huella | 1 |

## Siguiente paso

F1.8 — suite de seguridad: matriz RBAC parametrizada, tokens expirados, reutilizados y revocados, y e2e de los tres flujos públicos.
