---
fecha: 2026-12-09 15:28
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 0
slice: F0.5
tipo: infraestructura
resumen: Vitest, pre-commit y CI con tres jobs
---

# Vitest, pre-commit y CI con tres jobs

## Objetivo

Ejecutar F0.5: que romper una prueba, un tipo o el formato bloquee el avance antes de llegar a `main`, y que cualquier integrante tenga el mismo control en su máquina sin depender de la memoria.

## Qué se hizo

- Vitest 5 con jsdom, Testing Library y jest-dom en `frontend/`; 12 pruebas sobre cliente HTTP, login, guarda de rutas y panel.
- Scripts `npm run test` y `npm run test:watch`; `vitest.config.ts` separado del build.
- `.pre-commit-config.yaml` con hooks de higiene (espacios, fin de archivo, YAML, JSON, archivos grandes, conflictos de merge, fin de línea), Ruff y mypy en entorno aislado, y el verificador documental.
- `.github/workflows/ci.yml` con tres jobs: backend (Ruff, mypy, pytest, migraciones reversibles), frontend (tipos, pruebas, build) y documentación.
- `.gitattributes`: todo el repositorio en LF (`* text=auto eol=lf`), con `.ps1` y `.bat` en CRLF. Elimina el ruido de finales de línea entre sistemas.
- **Decisión de motor:** SQLite queda como definitivo. Se actualizó ADR-010 de `Propuesta` a `Aceptada` y se quitó el supuesto de migrar a Postgres por defecto.
- Se verificó el camino de respaldo de UUIDv7 (Python < 3.14) forzando la ausencia de `uuid.uuid7`: 200 identificadores únicos y ordenados.

## Archivos

- `frontend/vitest.config.ts`, `frontend/src/pruebas/configuracion.ts`.
- `frontend/src/shared/api/cliente.test.ts`.
- `frontend/src/features/auth/PaginaLogin.test.tsx`, `RequiereSesion.test.tsx`.
- `frontend/src/features/panel/PaginaPanel.test.tsx`.
- `frontend/tsconfig.json`, `frontend/package.json` — tipos de vitest y scripts.
- `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `.gitattributes`.
- `docs/adr/ADR-010-concurrencia.md` — SQLite aceptado.
- `pyproject.toml` — `pre-commit` en dependencias de desarrollo.
- `README.md`, `AGENTS.md` — comandos de prueba y de pre-commit.

## Decisiones

- **SEPARAR `vitest.config.ts` de `vite.config.ts`**: el build no arrastra configuración de pruebas y cada archivo tiene una responsabilidad.
- **mypy en entorno aislado de pre-commit** con sus dependencias declaradas: funciona sin tener el `.venv` activado y sin depender del Python global de cada integrante.
- **Todo en LF**: con integrantes en distintos sistemas, `core.autocrlf` producía archivos modificados que no cambiaban nada. El repositorio fija LF y solo los scripts de Windows quedan en CRLF.
- **Migraciones dentro del CI**: además de pytest, el pipeline aplica, revierte y vuelve a aplicar la migración contra una base nueva. Es la única forma de detectar una migración que no baja.
- **Python 3.13 en CI** en vez de 3.14: valida el respaldo de UUIDv7 y evita atarse a una versión muy reciente del runner.

## Pendientes

- F0.6: entorno ejecutable con `docker compose up` (bloqueado en esta máquina: Docker no está instalado).
- F0.7: backup/restore con prueba de restauración.
- Cobertura mínima obligatoria: no se fijó umbral todavía; conviene decidirlo al iniciar F1.1, cuando haya dominio real que medir.
- Prueba de carga de escritura (ADR-010) antes de F1.6.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest          # 26 passed
cd frontend; npm run test                     # 12 passed (4 archivos)
npm run typecheck                             # sin errores
npm run build                                 # build sin advertencias
```

Documentación y hooks:

```powershell
python scripts/verificar_proyecto.py
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

Resultado: todos los hooks en `Passed` y el verificador en `OK`.

## Siguiente paso

F0.6 — entorno ejecutable con `docker compose up` (API + web + seed mínimo). Requiere Docker instalado; si no está disponible, se deja documentado y se avanza a F0.7.
