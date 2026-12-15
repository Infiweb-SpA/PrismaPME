---
fecha: 2026-12-15 11:34
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 5
slice: T5.1
tipo: feature
resumen: Motor de reglas y alertas automaticas con deduplicacion, estado y sugerencias
---

# Motor de reglas y alertas automáticas con deduplicación, estado y sugerencias

## Objetivo

Implementar **T5.1**: evaluar las reglas activas del año contra Appoderado, hitos DIA y logro de talleres para generar alertas por estudiante y período, sin duplicados, con destinatario por rol, estado gestionable y una orientación sugerida.

## Qué se hizo

- **Dominio** (`domain/alertas/motor.py`): `EstadoAlerta` (`ABIERTA`, `EN_REVISION`, `RESUELTA`, `DESCARTADA`), etiquetas de tipo/operador, `formatear_numero`, `construir_mensaje_alerta` y `sugerencia_para_tipo` con orientaciones genéricas por tipo.
- **Modelo y migración `0022_alertas`**: tabla `alerta` con `establecimiento_id`, `anio_escolar_id`, `regla_id` (FK CASCADE), `estudiante_id` (FK RESTRICT), `tipo`, `periodo`, `valor`, `umbral`, `operador`, `destinatario`, `estado`, `mensaje`, `sugerencia` y unicidad `(regla_id, estudiante_id, periodo)`.
- **Motor** (`application/motor_alertas.py`):
  - Evalúa solo reglas `activa=True` del año.
  - **Appoderado** (`BRECHA_ACADEMICA`): promedio de notas por estudiante y `periodo` (ignora registros sin nota).
  - **DIA** (`BRECHA_DIA`): `puntaje_global` por estudiante e hito (ignora resultados solo con indicadores).
  - **Habilidades** (`HABILIDAD`): promedio de `% de logro` en evaluaciones de talleres por estudiante, período `Anual`.
  - **Convivencia** (`CONVIVENCIA`): aún sin fuente de datos (llega en T5.3).
  - Omite duplicados existentes por `(regla, estudiante, período)` sin importar el estado y devuelve `reglas_evaluadas`, `alertas_creadas` y `alertas_omitidas`.
  - Lista alertas con filtros por tipo, destinatario, estado y curso; permite cambiar el estado; año cerrado bloquea generación y cambio de estado (409).
  - Guarda en la nómina: no se puede borrar un estudiante con alertas generadas (409).
- **API** (`routes/alertas.py`): `POST /api/establecimientos/{id}/alertas/generar`, `GET .../alertas` y `PATCH .../alertas/{alerta_id}`; permisos `alertas.editar` (generar y estado) / `alertas.leer` (listar); auditoría `alertas.generadas` y `alerta.estado_actualizado`.
- **Frontend**:
  - Nueva pantalla `/alertas` con filtros de año, curso, tipo, destinatario y estado; botón **Generar alertas** con resumen; tabla de alertas con estudiante, curso, período, valor, destinatario, mensaje/sugerencia y selector de estado; solo lectura si el año está cerrado.
  - La pantalla de configuración se mueve a `/reglas-alerta` y el menú queda con **Alertas** y **Reglas de alerta**.
- **4 pruebas backend nuevas (345 en total)** y **3 frontend (75 en total)**.

## Archivos

- `src/prismapme/domain/alertas/{motor.py,__init__.py}`.
- `src/prismapme/infrastructure/db/models/alertas.py` y `models/__init__.py`.
- `migrations/versions/0022_alertas.py`.
- `src/prismapme/application/motor_alertas.py` y `application/academico.py`.
- `src/prismapme/interfaces/api/routes/alertas.py`.
- `frontend/src/features/alertas/{api.ts,PaginaAlertas.tsx,PaginaAlertas.test.tsx}`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx}`.
- `tests/test_motor_alertas_api.py` y `tests/test_alertas_dominio.py`.
- Plan, backlog y estado.

## Decisiones

- **Métrica implícita por tipo**: `BRECHA_ACADEMICA` usa el promedio de notas de Appoderado por período (escala 1..7), `BRECHA_DIA` el puntaje global de cada hito, `HABILIDAD` el promedio de `% de logro` de talleres (período `Anual`) y `CONVIVENCIA` queda reservada para T5.3. La asistencia de Appoderado no se evalúa todavía.
- **Deduplicación histórica**: la clave única `(regla, estudiante, período)` impide repetir alertas aunque estén resueltas o descartadas; si se edita una regla, las alertas previas se conservan con su snapshot de umbral/operador/destinatario/valor.
- **Snapshot en la alerta**: se guardan tipo, valor, umbral, operador y destinatario al momento de generar para que el historial no cambie si luego se edita la regla.
- **Sugerencias genéricas, no atribuidas al Manual**: el Manual de Buenas Prácticas Docentes no tiene fuente cargada; se deja un texto de orientación por tipo que se reemplazará por las estrategias oficiales cuando exista la fuente.
- **Eliminar una regla elimina sus alertas** (FK CASCADE); en cambio, un estudiante con alertas no puede borrarse (FK RESTRICT y guardia 409 en nómina).
- **Permisos reutilizados**: generar y cambiar estado exige `alertas.editar` (UTP/Sostenedor); listar exige `alertas.leer` (todos los roles escolares). Si Dirección/Docencia/Psicosocial deben cambiar estados, se evaluará separar un permiso de gestión en otro slice.

## Pendientes

- **Siguiente: T5.2** — derivación y seguimiento psicosocial con acceso restringido por campo y auditoría de lectura, revisando primero ADR-008 (datos sensibles/cifrado/retención).
- `BRECHA_ACADEMICA` no evalúa asistencia de Appoderado; si se requiere, definir su métrica/umbral en un slice posterior.
- `CONVIVENCIA` no genera alertas hasta que exista el módulo de T5.3.
- Sugerencias del Manual pendientes de fuente oficial.
- Al cambiar el estado de alertas, solo UTP/Sostenedor pueden hacerlo hoy.
- Siguen abiertos F0.6 (Docker), ADR-005 y ADR-008.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 345 passed · cobertura 93.40%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 105 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
.\.venv\Scripts\python.exe -m alembic downgrade 0021_reglas_alerta; alembic upgrade head
cd frontend; npm run test:coverage -- --testTimeout=20000
# 75 passed · 85.34/78.78/82.63/85.26 (se subió el timeout local porque jsdom estuvo lento)
npm run typecheck; npm run build
cd ..; python scripts/verificar_proyecto.py
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

Prueba manual: con reglas activas de notas (`<= 4.5`), DIA (`< 60`) y talleres (`<= 55`), cargar notas de Appoderado, hitos DIA y evaluaciones; en `/alertas` pulsar «Generar alertas» (debe crear 5 y omitir 0), volver a pulsar (0 creadas, 5 omitidas), filtrar por tipo/destinatario/curso, cambiar un estado y cerrar el año para comprobar el 409.

## Siguiente paso

**T5.2** — derivación y seguimiento psicosocial con acceso restringido por campo, auditoría de lectura y revisión previa de ADR-008.
