# AGENTS.md — Protocolo de trabajo para agentes

Este repositorio lo trabaja un equipo humano con distintos asistentes de IA. Este archivo es el **punto de entrada obligatorio**: define qué leer, en qué orden, y qué dejar registrado al terminar.

Si eres un agente y llegaste por primera vez, lee solo la sección 1 y ejecuta el verificador. No explores el repositorio completo.

---

## 1. Protocolo de inicio (leer solo esto)

| Orden | Archivo | Costo | Para qué |
|---|---|---|---|
| 1 | `docs/estado/ESTADO_ACTUAL.md` | ~1 página | Dónde está el proyecto y qué sigue |
| 2 | Tu slice en `docs/plan desarrollo/plan_de_ejecucion_y_hitos.md` | 1 tabla | Criterio de aceptación y DoD |
| 3 | `docs/adr/ADR-00X-*.md` | 1 archivo | Solo si tu tarea depende de esa decisión |
| 4 | Sección puntual de `docs/plan desarrollo/arquitectura_y_flujos_del_erp_escolar_pme.md` | 1 sección | Solo si necesitas contexto del flujo |

**No hagas:** recorrer el repositorio completo, abrir los 10 ADR, ni leer la bitácora entera. La bitácora es historial de auditoría, no contexto de arranque.

**Si `ESTADO_ACTUAL.md` no menciona tu tarea:** detente y pregunta. No inventes alcance.

**Antes de escribir código:** `python scripts/verificar_proyecto.py`. Si falla, el repositorio está inconsistente y hay que avisar.

---

## 2. Protocolo de cierre (obligatorio)

**Un avance = un commit = una entrada de bitácora.**

Al terminar cualquier avance, en este orden:

1. Verifica que el DoD del slice se cumple.
2. Ejecuta el verificador: `python scripts/verificar_proyecto.py`.
3. Crea la entrada de bitácora:

```powershell
python scripts/nuevo_avance.py --fase 0 --slice F0.1 --tipo documentacion --resumen "ADRs de Fase 0 redactados"
```

4. Completa el archivo generado en `docs/estado/bitacora/` (qué, archivos, decisiones, pendientes, verificación, siguiente paso).
5. Actualiza `docs/estado/ESTADO_ACTUAL.md`: fase, últimos avances, qué sigue y decisiones pendientes. La fecha de "Última actualización" debe ser **exactamente** la de la entrada de bitácora (el verificador lo exige).
6. Si tomaste una decisión técnica, crea o actualiza un ADR en `docs/adr/`.
7. Si cambió el alcance, actualiza primero el backlog y el plan de ejecución.
8. Commit siguiendo §4.

**Nunca** cierres una sesión sin bitácora. Es el único mecanismo que tiene el siguiente participante para ponerse al día sin leer tu conversación.

---

## 3. Reglas de trabajo

- **Unidad de entrega:** slice vertical (migración → dominio → caso de uso → API → pantalla → tests → demo).
- **Nada se programa** si no existe como slice con criterio de aceptación en el plan de ejecución.
- **Toda entidad transaccional** lleva `establecimiento_id` y `anio_escolar_id` (ADR-001, ADR-002).
- **Denegado por defecto** en permisos. El alcance se aplica en la capa de repositorio, no en cada endpoint.
- **Migraciones siempre reversibles.** Si no tiene `downgrade`, no se mergea.
- **No commitees secretos.** `.env` está ignorado; usa `.env.example`.
- **No renombres archivos de bitácora ni de ADR.** Son append-only; se corrigen con uno nuevo.
- **No borres trabajo ajeno.** Si encuentras algo que no entiendes, es trabajo de otra persona: pregunta antes de tocar.

---

## 4. Commits y ramas

- Rama: `fase0/F0-3-capa-de-datos`, `fase1/F1-2-sesion-jwt`.
- Commit: `feat(auth): refresh token rotativo con revocación`.
- Tipos: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `perf`.
- Un PR por slice. Un slice no se reabre para "agregarle algo": se crea otro.
- El commit debe dejar el verificador en verde.

---

## 5. Mapa del repositorio

| Ruta | Qué es | Cuándo leerlo |
|---|---|---|
| `docs/estado/ESTADO_ACTUAL.md` | Estado vigente del proyecto | Siempre, primero |
| `docs/estado/bitacora/` | Historial de avances (un archivo por avance) | Solo para auditar o buscar un antecedente |
| `docs/adr/` | Decisiones arquitectónicas | Solo la que afecte tu tarea |
| `docs/plan desarrollo/plan_de_ejecucion_y_hitos.md` | Slices, DoD, dependencias | Siempre, segundo |
| `docs/plan desarrollo/backlog_...md` | Alcance funcional por fases | Si necesitas el "qué" completo |
| `docs/plan desarrollo/arquitectura_...md` | Visión, roles y flujos | Referencia puntual |
| `docs/diagramas/esquema.excalidraw` | Mapa de capas del dominio | Referencia visual |
| `docs/articles-207508_estandar.pdf` | Fuente oficial de los 34 estándares | Al cargar el catálogo (T2.1) |
| `scripts/nuevo_avance.py` | Crea una entrada de bitácora | Al cerrar un avance |
| `scripts/verificar_proyecto.py` | Valida consistencia de la documentación (`--autoprueba` valida el propio verificador) | Antes de commitear y al arrancar |

---

## 6. Convención de la bitácora

Cada archivo en `docs/estado/bitacora/` se llama `AAAA-MM-DD-HHMM-slug.md` y empieza con este bloque, que el verificador lee:

```yaml
---
fecha: 2026-12-09 14:40
autor: nombre
agente: herramienta / modelo
fase: 0
slice: F0.1
tipo: documentacion
resumen: Una línea de menos de 120 caracteres
---
```

`tipo` admite: `planificacion`, `documentacion`, `feature`, `fix`, `refactor`, `prueba`, `infraestructura`.
`slice` admite un ID del plan (`F0.1`, `T2.3`, …), `planificacion` o `transversal`.

El cuerpo lleva siempre estas secciones: **Objetivo**, **Qué se hizo**, **Archivos**, **Decisiones**, **Pendientes**, **Verificación**, **Siguiente paso**.

---

## 7. Entorno local y comandos

Requisito: Python 3.11 o superior. Docker no es necesario para el backend.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn prismapme.main:app --reload --port 8000
```

| Comando | Uso |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest` | Pruebas |
| `.\.venv\Scripts\python.exe -m ruff check .` | Estilo |
| `.\.venv\Scripts\python.exe -m mypy` | Tipos |
| `.\.venv\Scripts\python.exe -m alembic upgrade head` | Aplicar migraciones |
| `.\.venv\Scripts\python.exe -m alembic check` | Detectar modelos sin migración |
| `.\.venv\Scripts\python.exe -m alembic revision --autogenerate -m "tema"` | Nueva migración |
| `.\.venv\Scripts\python.exe scripts\respaldar.py` | Respaldo verificado de la base |
| `.\.venv\Scripts\python.exe scripts\restaurar.py <respaldo> --forzar` | Restaurar |
| `python scripts/limpiar_tokens.py` | Poda de tokens vencidos (cron) |
| `python scripts/verificar_evidencias.py` | Integridad de las evidencias de firma |
| `python scripts/cargar_catalogo.py` | Carga idempotente del catálogo de estándares |
| `python scripts/verificar_proyecto.py` | Consistencia documental |
| `python scripts/nuevo_avance.py --help` | Registrar un avance |

Frontend (desde `frontend/`): `npm install`, `npm run dev`, `npm run build`, `npm run typecheck`, `npm run test`.
Vite reenvía `/health`, `/version` y `/api` a `http://127.0.0.1:8000`; la API debe estar corriendo.

Antes de commitear: `python -m pre_commit run --all-files` (una vez: `python -m pre_commit install`).
El CI en `.github/workflows/ci.yml` corre lo mismo: backend, frontend y documentación.

Alembic lee la URL de `PRISMAPME_DATABASE_URL`; nunca se escribe en `alembic.ini`.

Nunca commitear `.venv`, `.env` ni archivos `.sqlite`. Tampoco `.sqlite3-wal` ni `.sqlite3-shm`.
