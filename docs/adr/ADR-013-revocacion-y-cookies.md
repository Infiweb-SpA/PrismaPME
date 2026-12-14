# ADR-013 — Revocación inmediata y tokens fuera de `localStorage`

- **Estado:** Aceptada
- **Aprobada:** 2026-12-14 (mejoras acordadas al cerrar F1.8)
- **Fecha:** 2026-12-14
- **Fase:** 1 · **Slice:** F1.8
- **Afecta:** sesión (ADR-004), frontend, despliegue y pruebas de seguridad

## Contexto

ADR-004 dejó dos consecuencias abiertas:

1. Un access token sigue sirviendo hasta 15 minutos después del logout y hasta que expire si la cuenta se desactiva. Es aceptable para una sesión normal, pero no para "cerrar sesión en un computador compartido" ni para retirar acceso a alguien.
2. El frontend guardaba access y refresh en `localStorage`: cualquier XSS podía leerlos y seguir usando la sesión.

Ambas estaban en la lista de bloqueos del estado del proyecto.

## Decisión

**Denylist por `jti` + marca de revocación masiva; refresh en cookie HttpOnly y access solo en memoria.**

### Revocación del access token

- `logout` agrega el `jti` del access presentado a `access_token_revocado`. `usuario_actual` consulta esa tabla en cada petición autenticada.
- Para cortar **todas** las sesiones (reuso de refresh, desactivación) se guarda `usuario.sesiones_revocadas_en`. El JWT lleva un claim `rev` con esa marca al emitirse; si la marca cambió, el token se rechaza aunque su firma y expiración sean válidas.
- La comparación por marca evita el problema de resolución de segundos de `iat`.

### Navegador sin tokens persistentes

- El refresh viaja en una cookie `HttpOnly`, `SameSite=Lax`, `Path=/api/auth` y `Secure` fuera del entorno local. El JavaScript no puede leerla.
- El access token vive **solo en memoria**; al recargar se pide uno nuevo con la cookie.
- `refresh` y `logout` aceptan el token en el cuerpo (clientes API) o en la cookie (navegador).
- CSRF: `SameSite=Lax` no envía la cookie en POST de otro origen; además, las peticiones son JSON y mismo origen. Si algún día se expone una API cruzada, hará falta un token CSRF explícito.

### Cabeceras

- La API responde con `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`, `X-Content-Type-Options`, `X-Frame-Options` y `Referrer-Policy`.
- La SPA servida por nginx agrega una CSP de origen propio (`script-src 'self'`, `img-src data:` para el QR, `connect-src 'self'`).

### Poda

`scripts/limpiar_tokens.py` elimina refresh expirados o revocados hace más de 30 días y access revocados ya vencidos. Pensado para un cron diario.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Esperar a que expire el access (15 min) | Un equipo compartido o una cuenta dada de baja no pueden esperar. |
| Sesión en servidor para todo | Resuelve la revocación, pero complica el modo nube y no aporta sobre el refresh ya persistido. |
| Guardar el refresh en `localStorage` | Un XSS lo lee y sobrevive a la pestaña. |
| Poner también el access en cookie | Superficie CSRF en cada petición; en memoria basta y la renovación es transparente. |
| Token CSRF ahora | `SameSite=Lax` + JSON + mismo origen lo hacen innecesario; se agrega si aparece una API cruzada. |
| Lista de revocación en memoria | Se pierde al reiniciar; la base ya está disponible y es el punto único. |

## Consecuencias

### Positivas

- Logout y baja de cuenta cortan el acceso al instante, no en 15 minutos.
- Un XSS ya no encuentra tokens persistentes que robar.
- La API queda con cabeceras seguras por defecto.

### Costos

- Una consulta extra por petición autenticada para revisar el `jti`. Con SQLite y una fila por índice es barata; si creciera, se puede cachear.
- La denylist y la tabla de refresh necesitan poda programada.
- Fuera de local, la cookie exige HTTPS: `Secure` se activa solo.
- Los clientes que guardaban tokens en `localStorage` deben volver a iniciar sesión una vez tras el despliegue.

## Criterios de aceptación

- [x] Logout revoca el access token presentado de inmediato.
- [x] Reuso de refresh y desactivación cortan todos los access del usuario.
- [x] Reactivar una cuenta no resucita tokens anteriores.
- [x] El navegador no persiste tokens en `localStorage`.
- [x] La cookie del refresh es HttpOnly y SameSite=Lax.
- [x] API y SPA responden con cabeceras de seguridad.
- [x] Existe poda de tokens vencidos.
- [ ] Token CSRF si se expone una API de otro origen.
