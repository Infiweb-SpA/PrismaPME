---
fecha: 2026-12-11 11:12
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 1
slice: F1.1
tipo: feature
resumen: Establecimientos y anio escolar con regla de uno activo
---

# Establecimientos y año escolar con regla de un solo activo

## Objetivo

Ejecutar F1.1: que el establecimiento exista como entidad real y que el ciclo anual tenga reglas verificables — un solo año activo, año cerrado en solo lectura, y alta de establecimiento con RUT validado. Es el primer slice vertical completo del proyecto: dominio, aplicación, base de datos, API y pantalla.

## Qué se hizo

- **Dominio** (`domain/nucleo`): validación de RUT con módulo 11 (normalización, dígito verificador, formato con puntos y caso K), y máquina de estados del año escolar con transiciones explícitas.
- **Aplicación** (`application/nucleo.py`): casos de uso de establecimientos y años. Reglas: nombre mínimo, RUT válido y único, un solo año `ACTIVO`, no reactivar un año `CERRADO`, no editar un año `CERRADO`, fechas coherentes.
- **Errores compartidos** (`errores.py`): `DatosInvalidos`, `NoEncontrado` y `Conflicto`, con traducción automática a Problem Details (422, 404, 409). Los slices siguientes los heredan sin escribir handlers.
- **Conexión de la base a la API**: `create_app` crea el motor, lo deja en `app.state` y lo dispone en el cierre; la dependencia `obtener_uow` da una transacción por petición con commit o rollback.
- **API** (`/api/establecimientos`): listar, crear, obtener, listar años, crear año, actualizar año, activar y cerrar.
- **Frontend**: pantalla `/establecimientos` con lista de establecimientos, formulario de alta, selección, tabla de años con su estado y acciones de activar/cerrar. El módulo ya está habilitado en la barra lateral.
- **37 pruebas nuevas** (73 backend + 16 frontend): RUT, transiciones, endpoints y componente.

## Archivos

- `src/prismapme/errores.py`, `domain/nucleo/{estados,reglas,rut}.py`, `application/nucleo.py`.
- `src/prismapme/interfaces/api/{dependencias.py, routes/nucleo.py, problems.py, router.py}`.
- `src/prismapme/main.py` — motor, estado de la app y cierre ordenado.
- `src/prismapme/infrastructure/db/models/nucleo.py` — el enum de estado pasa al dominio.
- `src/prismapme/infrastructure/db/repository.py` — nuevo `filtrar(**campo=valor)`.
- `frontend/src/features/nucleo/{api.ts, PaginaEstablecimientos.tsx, PaginaEstablecimientos.test.tsx}`.
- `frontend/src/{App.tsx, estilos.css}`, `shared/componentes/Layout.tsx`.
- `tests/{test_rut.py, test_reglas_anio.py, test_nucleo_api.py}`, `tests/conftest.py`.

## Decisiones

- **El estado del año pasa al dominio** (`domain/nucleo/estados.py`). Estaba en el modelo ORM, lo que habría obligado al dominio a importar infraestructura.
- **Errores de negocio con `estado_http` propio** en vez de `HTTPException` en los casos de uso: la aplicación no conoce HTTP y la traducción ocurre una sola vez.
- **Activar un segundo año falla con 409** en vez de cerrar el anterior automáticamente: el cierre es una acción auditable, no un efecto colateral.
- **Un año cerrado no se reactiva**: se crea uno nuevo. Evita reabrir historia ya rendida.
- **Los endpoints de F1.1 no exigen autenticación** porque F1.2 (sesión y RBAC) todavía no existe. Es una exposición consciente y temporal; no debe salir de desarrollo.
- **El RUT del seed estaba mal** (`76.543.210-8`); al implementar el módulo 11 se corrigió a `76.543.210-3`.

## Pendientes

- **F1.2**: sesión y RBAC; al terminarlo hay que proteger `/api/establecimientos`.
- ADR-005 y ADR-008 siguen abiertos (negocio y legal), sin bloquear F1.
- Umbral de cobertura: aún sin definir.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest        # 73 passed
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy          # 32 archivos, sin errores
cd frontend; npm run test                   # 16 passed
npm run build                               # sin advertencias
```

Prueba contra el servidor real, con base temporal y migraciones aplicadas:

| Petición | Resultado |
|---|---|
| `POST /api/establecimientos` | 201, RUT normalizado a `76543210-3` |
| `POST .../anios` (2026) | 201, estado `PLANIFICACION` |
| `POST .../anios/{id}/activar` | 200, estado `ACTIVO` |
| `POST` activar un segundo año | **409** con mención del año activo |
| `POST .../cerrar` | 200, estado `CERRADO` |
| `PATCH` sobre el año cerrado | **409** «solo lectura» |

## Siguiente paso

F1.2 — autenticación y sesión: Argon2id, access corto, refresh rotativo revocable y bloqueo por intentos. Al cerrarlo, los endpoints de F1.1 quedan protegidos.
