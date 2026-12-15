---
fecha: 2026-12-15 11:54
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 5
slice: T5.2
tipo: feature
resumen: Derivacion y seguimiento psicosocial con cifrado en reposo y auditoria de lectura
---

# Derivación y seguimiento psicosocial con cifrado en reposo y auditoría de lectura

## Objetivo

Implementar **T5.2**: derivación y seguimiento psicosocial con acceso restringido por campo, tablas separadas de la nómina general, textos clínicos cifrados en reposo, estados de derivación y auditoría de cada lectura de ficha (ADR-008).

## Qué se hizo

- **Dominio** (`domain/psicosocial/reglas.py`): `EstadoDerivacion` (`PENDIENTE`, `EN_SEGUIMIENTO`, `CERRADA`) con transiciones `PENDIENTE → EN_SEGUIMIENTO/CERRADA` y `EN_SEGUIMIENTO → CERRADA`; normalización de textos clínicos (conserva saltos de línea, limpia espacios por línea, límites de largo).
- **Cifrado en reposo** (`infrastructure/security/campos.py`): Fernet (`cryptography`) con clave derivada de `PRISMAPME_PSICOSOCIAL_CLAVE` o, si está vacía, de `PRISMAPME_JWT_SECRETO`; los textos se guardan como `enc:v1:…`.
- **Modelos y migración `0023_psicosocial`** (tablas separadas de la nómina):
  - `derivacion_psicosocial`: estudiante, año, motivo cifrado, estado y quién la creó.
  - `ficha_psicosocial`: una por derivación (`antecedentes`, `observaciones`, `plan_intervencion` cifrados).
  - `seguimiento_psicosocial`: fecha, descripción cifrada y autor.
- **Casos de uso** (`application/psicosocial.py`): crear derivación, listar con filtros de estado/estudiante (sin campos clínicos), detalle con descifrado, cambio de estado con transiciones, upsert de ficha y alta de seguimientos; año cerrado bloquea escrituras (409).
- **API** (`routes/psicosocial.py`):
  - `POST/GET /api/establecimientos/{id}/derivaciones-psicosociales` (resumen sin campos clínicos).
  - `GET .../derivaciones-psicosociales/{id}` detalle clínico con `motivo`, `ficha` y `seguimientos`; cada lectura registra auditoría `psicosocial.ficha.leida` sin copiar contenido clínico.
  - `PATCH .../{id}` estado, `PUT .../{id}/ficha`, `POST .../{id}/seguimientos`.
  - Permisos existentes `psicosocial.leer`/`psicosocial.editar`; auditoría también de listado (`psicosocial.derivaciones.listadas`) y escrituras.
- **Privacidad en nómina**: el listado de estudiantes no expone campos clínicos; borrar un estudiante con derivación devuelve 409 con mensaje genérico que no revela la existencia de la derivación.
- **Frontend** (`/psicosocial`): menú «Psicosocial»; creación de derivación con estudiante y motivo; listado con filtro de estado y botón «Ver ficha»; detalle con motivo, cambio de estado según transiciones, formulario de ficha clínica, tabla y formulario de seguimientos; todo en solo lectura si el año está cerrado. La consulta de ficha solo ocurre al abrirla.
- **5 pruebas backend nuevas (350 en total)** y **3 frontend (78 en total)**, incluyendo verificación de que la base guarda texto cifrado y de que la auditoría de lectura no contiene el contenido clínico.
- Dependencia nueva: `cryptography>=42`. `PRISMAPME_PSICOSOCIAL_CLAVE` documentada en `.env.example`.

## Archivos

- `src/prismapme/domain/psicosocial/{__init__.py,reglas.py}`.
- `src/prismapme/infrastructure/security/campos.py`.
- `src/prismapme/infrastructure/db/models/psicosocial.py` y `models/__init__.py`.
- `migrations/versions/0023_psicosocial.py`.
- `src/prismapme/application/psicosocial.py` y `application/academico.py`.
- `src/prismapme/interfaces/api/routes/psicosocial.py` y `router.py`.
- `src/prismapme/config.py`, `.env.example`, `pyproject.toml`.
- `frontend/src/features/psicosocial/{api.ts,PaginaPsicosocial.tsx,PaginaPsicosocial.test.tsx}`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx}`.
- `tests/test_psicosocial_api.py` y `tests/test_psicosocial_dominio.py`.
- Plan, backlog y estado.

## Decisiones

- **Tablas separadas y salida por campo**: la ficha clínica y los seguimientos viven fuera de la nómina; el listado y las respuestas de alta/estado solo devuelven metadatos (estudiante, curso, estado, fechas) y el detalle clínico solo se entrega en el endpoint de ficha, que queda auditado.
- **Auditoría de lectura sin contenido clínico**: `psicosocial.ficha.leida` guarda usuario, IP, request id, estudiante y derivación, pero no copia motivo, ficha ni seguimientos al log de auditoría.
- **Cifrado a nivel de campo** con Fernet y clave fuera de la base: `PRISMAPME_PSICOSOCIAL_CLAVE` o derivación SHA-256 del `jwt_secreto`; se documenta que rotar la clave deja ilegibles los campos ya cifrados.
- **Minimización en el borrado**: el 409 de nómina no menciona «psicosocial» para no filtrar información sensible a un rol sin permiso.
- **Transiciones explícitas** para evitar reabrir derivaciones cerradas; cualquier cambio de estado se audita.
- **Solo roles con `psicosocial.*`**: UTP, Dirección y Docencia reciben 403 en todos los endpoints; Sostenedor y Psicosocial acceden según la matriz RBAC. Si en el futuro Docencia debe solicitar derivaciones sin ver campos clínicos, se diseñará un endpoint de solicitud mínima con permiso propio.
- **ADR-008 sigue en Propuesta**: se implementaron las capas técnicas de acceso por campo, auditoría de lectura y cifrado en reposo; consentimiento del apoderado, política de retención y validación legal siguen pendientes de negocio/legal.

## Pendientes

- **Siguiente: T5.3** — convivencia formativa y medidas reparadoras con seguimiento.
- Después T5.4: libro digital de entrevistas con firma reutilizando F1.6.3/F1.7.
- ADR-008: falta definir y aplicar política de retención, consentimiento y rotación/gestión de la clave de cifrado; el estado del ADR no cambia a Aceptada.
- No hay edición/borrado de derivaciones ni de seguimientos; si negocio lo pide, va en otro slice.
- No hay solicitud de derivación por parte de docentes/UTP sin ver ficha clínica.
- Siguen abiertos F0.6 (Docker) y ADR-005.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 350 passed · cobertura 93.66%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 111 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
.\.venv\Scripts\python.exe -m alembic downgrade 0022_alertas; alembic upgrade head
cd frontend; npm run test:coverage -- --testTimeout=20000
# 78 passed · 85.72/79.14/83.38/85.69 (se subió el timeout local porque jsdom estuvo lento)
npm run typecheck; npm run build
cd ..; python scripts/verificar_proyecto.py
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

Prueba manual: iniciar sesión con rol Psicosocial, crear una derivación en `/psicosocial`, abrir la ficha (consulta auditada), guardar ficha y un seguimiento, cambiar estado a `EN_SEGUIMIENTO` y `CERRADA`; verificar en auditoría los eventos `psicosocial.ficha.leida` sin contenido clínico; con Docente/UTP confirmar el 403.

## Siguiente paso

**T5.3** — convivencia formativa y medidas reparadoras con seguimiento, permisos `convivencia.*`, año cerrado en solo lectura y auditoría.
