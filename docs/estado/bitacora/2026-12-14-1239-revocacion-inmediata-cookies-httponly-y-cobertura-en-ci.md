---
fecha: 2026-12-14 12:39
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 1
slice: transversal
tipo: feature
resumen: Revocacion inmediata, cookies HttpOnly y cobertura en CI
---

# Revocación inmediata, cookies HttpOnly y cobertura en CI

## Objetivo

Aplicar las cinco mejoras acordadas al cerrar F1.8: cortar el access token al instante, limitar intentos de login por IP, podar tokens, sacar los tokens de `localStorage` con CSP, y fijar un umbral de cobertura en CI.

## Qué se hizo

- **Revocación inmediata (ADR-013)**: migración `0007` con la tabla `access_token_revocado` y `usuario.sesiones_revocadas_en`. El JWT lleva `jti` y un claim `rev`; el logout agrega el `jti` a la denylist y una revocación masiva (reuso de refresh o desactivación) cambia la marca, invalidando todos los access anteriores. Reactivar una cuenta no resucita tokens viejos.
- **Límite de login por IP**: 20 intentos por minuto (configurable) además del bloqueo por cuenta. Los limitadores viven en `app.state`, no en el módulo, para que cada instancia y cada prueba tenga su contador.
- **Poda de tokens**: `auth.limpiar_tokens` y `scripts/limpiar_tokens.py` borran refresh expirados o revocados hace más de 30 días y access revocados ya vencidos.
- **Navegador sin tokens persistentes**: el refresh viaja en cookie `HttpOnly`, `SameSite=Lax`, `Path=/api/auth` y `Secure` fuera de local; el access vive solo en memoria y al recargar se recupera con la cookie. `refresh` y `logout` aceptan token en cuerpo (API) o cookie (web).
- **CSP y cabeceras**: la API responde con `Content-Security-Policy: default-src 'none'`, `nosniff`, `DENY` y `no-referrer`; nginx sirve la SPA con CSP de origen propio y `img-src data:` para el QR.
- **Cobertura en CI**: backend con `--cov-fail-under=90` (hoy **91.94%** con ramas) y frontend con umbrales 80/70/78/80 (hoy 83.77/74.03/80.57/83.68). `npm run test:coverage` reemplaza a `npm run test` en el job.
- **12 pruebas nuevas de backend** (210 en total); frontend sigue en 34 y ahora mide cobertura.

## Archivos

- `src/prismapme/infrastructure/db/models/seguridad.py`, `migrations/versions/0007_revocacion_access.py`.
- `src/prismapme/infrastructure/security/tokens.py` — `jti`, `rev` y datos tipados del token.
- `src/prismapme/application/auth.py` — denylist, revocación masiva y poda.
- `src/prismapme/application/usuarios.py` — la desactivación también corta los access.
- `src/prismapme/interfaces/api/{dependencias,limites,middleware}.py`, `routes/auth.py`, `main.py`.
- `frontend/src/shared/api/cliente.ts`, `features/auth/contexto.tsx` y sus pruebas.
- `deploy/nginx.conf`, `frontend/index.html`, `frontend/vite.config.ts`, `package.json`, `package-lock.json`.
- `pyproject.toml`, `.github/workflows/ci.yml`, `.env.example`.
- `scripts/limpiar_tokens.py`, `tests/test_revocacion_access.py`, `tests/test_limpieza_tokens.py`, `tests/test_endurecimiento_http.py`.
- `docs/adr/ADR-013-revocacion-y-cookies.md`, `AGENTS.md`, plan y estado.

## Decisiones

- **Marca `rev` en el JWT, no comparación de `iat`**: `iat` tiene resolución de segundos y no distingue tokens emitidos en el mismo segundo de la revocación. La marca se copia del usuario y se invalida al cambiarla.
- **Cookies solo para el refresh**: el access en memoria evita CSRF en cada petición; la renovación al recargar es transparente. `SameSite=Lax` bloquea el POST cruzado.
- **Limitador por aplicación**: un contador global de módulo hacía que las pruebas (y dos apps en el mismo proceso) compartieran estado.
- **Umbrales conservadores**: 90% backend con ramas y 80% frontend; se pueden subir cuando las páginas con menor cobertura tengan más pruebas.

## Pendientes

- Si aparece una API de otro origen, hará falta un token CSRF explícito y CORS.
- La comprobación de la denylist agrega una consulta por petición autenticada; si el volumen crece, se puede cachear.
- Tras desplegar este cambio, las sesiones guardadas en `localStorage` dejan de servir: cada persona inicia sesión una vez.
- Las mejoras no cambian el alcance funcional pendiente: sigue la Fase 2 (T2.0).
- Siguen abiertas las decisiones de ADR-005 y ADR-008.

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q --cov=prismapme --cov-branch --cov-fail-under=90
# 210 passed · cobertura 91.94%

.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 60 archivos, sin errores
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic check    # Sin operaciones nuevas
cd frontend; npm run test:coverage             # 34 passed, umbrales OK
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Migración reversible probada: `head → 0006 → head` con `alembic check` limpio.

## Siguiente paso

Fase 2 — detallar sus slices y comenzar por T2.0: cursos, estudiantes y apoderados con validación de RUN y vínculo estudiante-apoderado.
