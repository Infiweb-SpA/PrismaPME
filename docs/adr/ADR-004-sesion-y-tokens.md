# ADR-004 — Sesión: JWT corto + refresh revocable

- **Estado:** Aceptada
- **Aprobada:** 2026-12-09 (por instrucción del responsable del proyecto)
- **Fecha:** 2026-12-09
- **Fase:** 0 · **Slice:** F0.1
- **Afecta:** autenticación, RBAC, audit log, accesos públicos

## Contexto

El sistema corre en dos modos: servicio local on-premise y servidor en nube. Necesita sesiones revocables (un docente que deja el establecimiento no debe conservar acceso) y, al mismo tiempo, soportar enlaces públicos de corta vida sin cuenta de usuario.

## Decisión

Modelo híbrido:

- **Access token** JWT con expiración de 15 minutos, sin estado.
- **Refresh token** persistido en base, rotativo en cada uso y revocable; expira a los 7 días.
- Contraseñas con **Argon2id**.
- Bloqueo temporal tras N intentos fallidos.
- Los enlaces públicos usan tokens firmados separados, de vida corta y un solo uso (ver slice F1.6). No son sesiones.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| JWT sin refresh ni estado | No permite revocar acceso de inmediato. |
| Sesión en servidor pura | Simple y revocable, pero complica el modo nube con múltiples instancias y no resuelve los enlaces públicos. |
| Refresh de larga duración no rotativo | Un token robado da acceso indefinido. |

## Consecuencias

### Positivas

- Revocación efectiva en el siguiente refresh (≤ 15 min en el peor caso, inmediata con lista de revocación).
- Sirve igual en on-premise y en nube.
- La rotación detecta reutilización de refresh token.

### Costos

- Hay que mantener y limpiar la tabla de refresh tokens.
- Complejidad mayor que una sesión simple.

## Criterios de aceptación

- [x] Logout invalida el refresh en base.
- [x] Reutilizar un refresh ya rotado cierra todas las sesiones de ese usuario.
- [x] Un access expirado devuelve 401 y no 403.
- [x] Los intentos fallidos quedan auditados.
