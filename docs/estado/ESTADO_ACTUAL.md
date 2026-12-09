# Estado actual — PrismaPME

> Archivo de lectura obligatoria al iniciar cualquier sesión. Mantenerlo bajo una página.
> Se actualiza junto con cada entrada de bitácora.

## En una línea

Fase 0 cerrada salvo F0.6: todo funciona y está probado en local, pero el arranque en contenedor nunca se ejecutó porque no hay Docker en la máquina.

## Fase actual

**Fase 0 — Fundaciones técnicas.** Último slice cerrado: **F0.7** (respaldos y restauración).
Pendiente único: **F0.6** escrito pero **no verificado**.

## Últimos avances

1. `2026-12-09 15:36` — Respaldos verificados con prueba de restauración → `bitacora/2026-12-09-1536-respaldos-verificados-con-prueba-de-restauracion.md`
2. `2026-12-09 15:28` — Vitest, pre-commit y CI con tres jobs → `bitacora/2026-12-09-1528-vitest-pre-commit-y-ci.md`
3. `2026-12-09 15:18` — Esqueleto frontend React con login simulado y estado de la API → `bitacora/2026-12-09-1518-esqueleto-frontend.md`

## Avance por fase

| Fase | Slices | Hechos | Estado |
|---|---|---|---|
| 0 — Fundaciones | 7 | 6 | Cerrada salvo F0.6 (no verificado) |
| 1 — Identidad y alcance | 10 | 0 | No iniciada |
| 2 — Catálogo PME y planes locales | 5 | 0 | No iniciada |
| 3 — Talleres e instrumentos | 4 | 0 | No iniciada |
| 4 — Ingesta DIA y comparativas | 4 | 0 | No iniciada |
| 5 — Alertas y convivencia | 5 | 0 | No iniciada |
| 6 — Evidencias y expediente | 5 | 0 | No iniciada |

## Qué sigue

**Credenciales de demostración:** cualquier correo válido y la clave `demo` (autenticación simulada, se reemplaza en F1.2).

Antes de F1.1 hay dos decisiones abiertas que conviene cerrar:

1. **ADR-005** — alcance legal de la firma.
2. **ADR-008** — marco de datos personales de menores y retención.

Ambas condicionan el modelo de datos de la Fase 5. También falta acordar el **umbral de cobertura** mínimo al iniciar F1.1.

## Cómo levantarlo

```powershell
.\.venv\Scripts\python.exe -m uvicorn prismapme.main:app --reload --port 8000
```

```powershell
cd frontend
npm run dev
```

En VS Code: `F5` → **Todo: API + Frontend**.

Con Docker (sin verificar en esta máquina):

```powershell
docker compose up --build   # interfaz en http://127.0.0.1:8080
```

## Respaldos

```powershell
.\.venv\Scripts\python.exe scripts\respaldar.py
.\.venv\Scripts\python.exe scripts\restaurar.py <respaldo> --forzar
```

Procedimiento completo en `docs/operacion/respaldos.md`.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest            # 38 pruebas
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
cd frontend; npm run test; npm run build; cd ..
python scripts/verificar_proyecto.py
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

## Decisiones pendientes

| ADR | Tema | Requiere |
|---|---|---|
| ADR-005 | Alcance legal de la firma | **Negocio** |
| ADR-008 | Datos sensibles de menores | **Negocio y legal** |

Aceptadas: ADR-001 (alcance por establecimiento), ADR-002 (año escolar), ADR-003 (UUIDv7), ADR-004 (JWT + refresh), ADR-006 (CLP entero), ADR-007 (almacenamiento local/S3), ADR-009 (SQLAlchemy agnóstico) y ADR-010 (**SQLite como motor definitivo**).

## Bloqueos

- **Docker no instalado**: F0.6 no se puede verificar aquí. `docker compose up` nunca se ejecutó.
- La prueba de carga de escritura (ADR-010) sigue pendiente antes de F1.6.
- Los archivos de evidencia no entran en el respaldo actual; se incorpora en Fase 6 (ADR-007).

## Última actualización

`2026-12-09 15:36` — paulcitronico (agente: opencode / deepseek-v4.1-flash)
