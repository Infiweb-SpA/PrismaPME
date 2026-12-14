---
fecha: 2026-12-14 12:22
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 1
slice: F1.8
tipo: prueba
resumen: Suite de seguridad: matriz RBAC, tokens y e2e publicos
---

# Suite de seguridad: matriz RBAC, tokens y e2e públicos

## Objetivo

Ejecutar F1.8 y cerrar la Fase 1: probar que los cinco roles solo pueden lo que dice el catálogo, que una sesión no se puede reutilizar fuera de su ventana y que los tres flujos públicos funcionan de punta a punta sin filtrar datos entre establecimientos.

## Qué se hizo

- **Matriz RBAC parametrizada** (`tests/test_matriz_rbac.py`): una prueba por rol que compara los permisos persistidos con `MATRIZ_PERMISOS`, y otra que recorre 11 endpoints reales exigiendo 2xx o 403 según el catálogo. Incluye revocación del rol y unión de permisos entre establecimientos.
- **Sesión endurecida** (`tests/test_seguridad_sesion.py`): refresh vencido, refresh usado como access, access usado como refresh, token con `type` incorrecto, token firmado con otro secreto, usuario desactivado (no puede entrar ni conservar sesión), logout que solo revoca su token y respuestas ante refresh vacío/inventado.
- **E2E de los tres flujos públicos** (`tests/test_flujos_publicos_e2e.py`): salida, reunión y entrevista parametrizados; crear enlace, consultar actividad, firmar, impedir RUN repetido, verificar cada comprobante, cerrar y comprobar que los registros y las evidencias sobreviven al cierre.
- **Ajuste de catálogo**: `PSICOSOCIAL` podía administrar accesos pero no listarlos (la pantalla `/accesos` fallaba al cargar); se agregó `accesos.leer`.
- **Mitigación de canal lateral**: el login verifica un hash ficticio cuando el correo no existe o la cuenta está inactiva, para no revelar por tiempo si el usuario está registrado.
- **Criterios de ADR-004 marcados**: logout, reuso de refresh, access expirado y auditoría de intentos quedan con prueba automatizada.
- **29 pruebas nuevas** (198 en total); el frontend no cambió (34).

## Archivos

- `tests/test_matriz_rbac.py` — matriz parametrizada por rol.
- `tests/test_seguridad_sesion.py` — tokens, refresh y cuentas desactivadas.
- `tests/test_flujos_publicos_e2e.py` — los tres flujos completos.
- `src/prismapme/domain/seguridad/catalogo.py` — `accesos.leer` para PSICOSOCIAL.
- `src/prismapme/infrastructure/security/claves.py` y `application/auth.py` — verificación ficticia de tiempo constante.
- `docs/adr/ADR-004-sesion-y-tokens.md`, plan, backlog y estado.

## Decisiones

- **La expectativa sale del catálogo**: la matriz de prueba no repite a mano quién puede qué; deriva `permitido` de `MATRIZ_PERMISOS`. Si una ruta y el catálogo se separan, la prueba falla.
- **El caso de `nucleo.editar` usa `PATCH` del año**: activar un segundo año exige cerrar el primero; probar la transición introducía estado que no aporta a la matriz.
- **El logout se comprueba en base**: repetir el refresh de un token ya cerrado se interpreta como reuso y revoca todas las sesiones (ADR-004); el test verifica la fila revocada y que la otra sesión sigue viva.
- **Hash ficticio en login**: el mensaje ya era idéntico; el tiempo no lo era. El costo es una verificación Argon2 extra solo en los intentos con correo inexistente o cuenta inactiva.

## Pendientes

- Un access token sigue siendo válido hasta 15 minutos después del logout: es la consecuencia documentada de ADR-004. Revocarlo al instante exigiría una lista de revocación por `jti`.
- No hay límite de solicitudes en `/auth/login`; el bloqueo es por cuenta. Un limitador por IP queda para cuando se defina el despliegue (el actual es en memoria).
- La Fase 1 queda cerrada; el siguiente trabajo es la Fase 2 (catálogo PME y T2.0 de cursos, estudiantes y apoderados).
- Siguen abiertas las decisiones de negocio ADR-005 (validez legal) y ADR-008 (datos sensibles de menores).

## Verificación

```powershell
.\.venv\Scripts\python.exe -m pytest -q        # 198 passed (29 nuevas)
.\.venv\Scripts\python.exe -m ruff check .     # All checks passed
.\.venv\Scripts\python.exe -m mypy             # 60 archivos, sin errores
cd frontend; npm run test                      # 34 passed
npm run typecheck; npm run build
python scripts/verificar_proyecto.py
```

Cobertura de la matriz: 5 roles × 11 endpoints, con expectativa derivada del catálogo.

| Rol | Puede crear establecimientos | Administra roles | Crea accesos | Lee auditoría |
|---|---|---|---|---|
| SOSTENEDOR | Sí | Sí | Sí | Sí |
| DIRECTOR | No | No | Sí | Sí |
| UTP | No | No | No | No |
| DOCENTE | No | No | Sí | No |
| PSICOSOCIAL | No | No | Sí | No |

## Siguiente paso

Fase 2 — detallar sus slices al nivel de la Fase 1 y comenzar por T2.0: CRUD de cursos, estudiantes y apoderados con validación de RUN y vínculo estudiante-apoderado.
