---
fecha: 2026-12-09 15:18
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 0
slice: F0.4
tipo: feature
resumen: Esqueleto frontend React con login simulado y estado de la API
---

# Esqueleto frontend React con login simulado y estado de la API

## Objetivo

Ejecutar F0.4: dejar la aplicación web en pie con la forma que tendrán todos los módulos, para que las fases siguientes no inventen router, layout, cliente HTTP ni manejo de estado por cada pantalla.

## Qué se hizo

- Proyecto Vite + React 19 + TypeScript en `frontend/`, con alias `@/*` y build de producción.
- Proxy de desarrollo en Vite: `/health`, `/version` y `/api` se reenvían a FastAPI. Las rutas del cliente son relativas, así que no hay URL de API embebida ni CORS que configurar.
- Cliente HTTP único (`shared/api/cliente.ts`) que traduce Problem Details a `ErrorApi` con estado, título, detalle y el `request_id` del backend.
- Sesión simulada (`features/auth/contexto.tsx`): cualquier correo válido con clave `demo`, persistida en `localStorage` y marcada explicitamente como MOCK para reemplazar en F1.2.
- Guarda de rutas `RequiereSesion` con redirección a `/login`.
- Layout con barra lateral de módulos, indicando en qué fase se habilita cada uno, y cabecera con usuario y salida.
- Panel con dos tarjetas: estado de `/health` (con insignia Operativo / Sin respuesta) y datos de `/version`. Errores de red y errores de API se muestran con su detalle.
- CSS propio con variables y adaptación a móvil; sin framework de estilos para no sumar dependencia.
- Configuración de VS Code versionada: `launch.json` (API, pytest, pytest del archivo actual, Vite y un compuesto API+Frontend), `settings.json` y `extensions.json`.

## Archivos

- `frontend/` — `package.json`, `tsconfig.json`, `vite.config.ts`, `index.html` y `src/`.
- `frontend/src/shared/api/` — `cliente.ts`, `sistema.ts`.
- `frontend/src/features/auth/` — `contexto.tsx`, `RequiereSesion.tsx`, `PaginaLogin.tsx`.
- `frontend/src/features/panel/PaginaPanel.tsx` — panel con estado de la API.
- `frontend/src/shared/componentes/Layout.tsx`.
- `frontend/src/estilos.css`.
- `.vscode/` — `launch.json`, `settings.json`, `extensions.json`.
- `README.md`, `AGENTS.md` — comandos del frontend.
- `docs/plan desarrollo/` — F0.4 marcado y tabla de control actualizada.

## Decisiones

- **Sin Tailwind**: un solo archivo CSS con variables cubre el esqueleto y evita una dependencia y un paso de build más. Se puede migrar cuando existan varias pantallas.
- **Proxy en vez de CORS**: en desarrollo Vite reenvía al backend y en producción todo vive en el mismo origen. No hay `Access-Control-Allow-Origin` que mantener.
- **Rutas relativas**: `fetch("/health")` funciona igual en desarrollo, en preview y detrás de un proxy inverso.
- **TypeScript 7 eliminó `baseUrl`**: los `paths` del `tsconfig` se declararon relativos (`./src/*`). Queda anotado porque es un cambio que rompe guías antiguas.
- La sesión vive en `localStorage` solo para poder demostrar el flujo; no es un mecanismo de seguridad.

## Pendientes

- F0.5: vitest para el frontend, pre-commit y pipeline de CI.
- F1.2 reemplaza la sesión simulada por el cliente real de autenticación.
- No hay pruebas automatizadas de frontend todavía: el DoD se cubrió con build y verificación manual del proxy (excepción registrada, F0.5 las introduce).

## Verificación

```powershell
cd frontend
npm run build
```

Resultado: `tsc --noEmit` sin errores y build de producción sin advertencias (75 módulos, 301 kB de JS, 6.6 kB de CSS).

Además se levantaron API y Vite en paralelo y se comprobó el camino completo:

- `GET http://127.0.0.1:5173/` → 200, contiene `#root` y la entrada `main.tsx`.
- `GET http://127.0.0.1:5173/health` → `{"status":"ok","app":"PrismaPME","version":"0.1.0","environment":"local"}`, es decir, el proxy llega a FastAPI.
- `GET http://127.0.0.1:5173/src/main.tsx` → 200 con el módulo transformado por Vite.

## Siguiente paso

F0.5 — calidad y CI: vitest para el frontend, pre-commit y pipeline `lint + test + build`.
