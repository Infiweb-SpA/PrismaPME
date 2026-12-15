---
fecha: 2026-12-15 10:47
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 5
slice: T5.0
tipo: feature
resumen: Configuracion de reglas de alerta por ano con permisos alertas
---

# Configuración de reglas de alerta por año con permisos `alertas.*`

## Objetivo

Arrancar la Fase 5 detallando sus slices e implementando **T5.0**: permitir que UTP configure reglas de alerta por establecimiento y año con tipo, operador, umbral (0..100), destinatario por rol y activación anual, como insumo del motor de alertas de T5.1.

## Qué se hizo

- **Dominio** (`domain/alertas/reglas.py`): enums `TipoAlerta` (`BRECHA_ACADEMICA`, `BRECHA_DIA`, `HABILIDAD`, `CONVIVENCIA`), `OperadorAlerta` (`MENOR_QUE`, `MENOR_O_IGUAL`, `MAYOR_QUE`, `MAYOR_O_IGUAL`) y `DestinatarioAlerta` (`DIRECTOR`, `UTP`, `DOCENTE`, `PSICOSOCIAL`); normalización de nombre (2..160) y descripción (hasta 1000); validación de umbral finito en 0..100 con redondeo a 2 decimales; helper puro `evaluar_umbral` listo para T5.1.
- **Modelo y migración `0021_reglas_alerta`**: tabla `regla_alerta` con `establecimiento_id`, `anio_escolar_id`, `nombre` único por año, `descripcion`, `tipo`, `operador`, `umbral`, `destinatario` y `activa`.
- **Casos de uso** (`application/alertas.py`): crear, listar con filtros por año/tipo/destinatario/estado, detalle, actualizar y eliminar. Nombre único por año sin distinguir mayúsculas (409); año cerrado bloquea escritura (409).
- **API** (`routes/alertas.py`): CRUD en `/api/establecimientos/{id}/reglas-alerta` con permisos nuevos `alertas.leer` y `alertas.editar`, y auditoría `regla_alerta.creada`, `.actualizada` y `.eliminada`.
- **Permisos**: `alertas.leer` para Director, UTP, Docente y Psicosocial; `alertas.editar` solo para UTP (y Sostenedor por matriz completa). En bases existentes hay que ejecutar `python -m prismapme.infrastructure.db.demo` para sembrar los permisos nuevos.
- **Frontend `/alertas`**: se habilita «Reglas de alerta» en el menú; filtros por año y tipo; formulario de creación/edición con nombre, descripción, tipo, operador, umbral, destinatario y estado activo; tabla con condición legible, destinatario, insignia Activa/Inactiva y acciones editar, activar/desactivar y eliminar; año cerrado en solo lectura.
- **9 pruebas backend nuevas (341 en total)** y **3 frontend (72 en total)**.

## Archivos

- `src/prismapme/domain/alertas/{__init__.py,reglas.py}`.
- `src/prismapme/infrastructure/db/models/alertas.py` y `models/__init__.py`.
- `migrations/versions/0021_reglas_alerta.py`.
- `src/prismapme/application/alertas.py`.
- `src/prismapme/interfaces/api/routes/alertas.py` y `router.py`.
- `src/prismapme/domain/seguridad/catalogo.py`.
- `frontend/src/features/alertas/{api.ts,PaginaReglasAlerta.tsx,PaginaReglasAlerta.test.tsx}`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx}`.
- `tests/test_alertas_api.py` y `tests/test_alertas_dominio.py`.
- Plan, backlog y estado.

## Decisiones

- **Operador explícito además del umbral**: el enunciado pide umbral, tipo, destinatario y activación; se agrega `operador` (por defecto `MENOR_O_IGUAL`) para que la regla sea inequívoca al evaluarla en T5.1 (por ejemplo, notas `<= 4.5` o convivencia `> 3`).
- **Escala 0..100 para el umbral**: permite usar el mismo campo para notas (1..7), asistencia (%), DIA (0..100) y `% de logro`, evitando rangos distintos por tipo.
- **Destinatario por rol, no por usuario**: reutiliza el modelo RBAC y las asignaciones del establecimiento; se excluye `SOSTENEDOR` porque las alertas son escolares.
- **Activación por año**: cada regla pertenece a un año escolar y tiene `activa`; no existen reglas globales entre años. Si un año está cerrado, las reglas quedan en solo lectura.
- **Permisos nuevos denegados por defecto**: `alertas.leer` es amplio porque T5.1 mostrará alertas a los roles involucrados; `alertas.editar` queda en UTP (y Sostenedor), coherente con la descripción del rol.
- **Nombre único por año comparado con `casefold`** además de la restricción única de base, para dar un 409 claro.
- **`evaluar_umbral` en dominio puro**: T5.1 solo tendrá que decidir qué valor compara por cada tipo y período.

## Pendientes

- **Siguiente: T5.1** — motor de reglas y alertas automáticas sobre Appoderado, DIA, habilidades y convivencia, con estado y destinatario por rol.
- Convivencia aún no tiene datos (llega en T5.3), aunque el tipo `CONVIVENCIA` ya está reservado.
- Las sugerencias del Manual de Buenas Prácticas Docentes quedan condicionadas a conseguir la fuente propia.
- No hay plantillas ni endpoint para copiar reglas entre años; se recrean o duplican manualmente.
- En una base existente ejecutar `demo` tras `alembic upgrade head` para actualizar el catálogo de permisos (`alertas.*`).
- Siguen abiertos F0.6 (Docker), ADR-005 y ADR-008.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 341 passed · cobertura 93.21%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 103 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
.\.venv\Scripts\python.exe -m alembic downgrade 0020_resultados_dia; alembic upgrade head
cd frontend; npm run test:coverage -- --testTimeout=20000
# 72 passed · 85.04/78.45/82.03/84.97 (se subió el timeout local porque jsdom estuvo lento)
npm run typecheck; npm run build
cd ..; python scripts/verificar_proyecto.py
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

Prueba manual: en `/alertas` crear una regla «Notas bajas» (`BRECHA_ACADEMICA`, `MENOR_O_IGUAL`, 50, `DIRECTOR`, activa), intentar duplicarla con otro uso de mayúsculas (409), editarla a 45, desactivarla, filtrar por tipo, eliminar; cerrar el año y comprobar que todo queda deshabilitado.

## Siguiente paso

**T5.1** — motor de reglas y alertas automáticas: evaluar reglas activas del año contra Appoderado, hitos DIA y logro de talleres (y convivencia cuando exista), generar alertas sin duplicados con destinatario y estado.
