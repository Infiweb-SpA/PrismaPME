# ADR-006 — Presupuesto en CLP entero

- **Estado:** Aceptada
- **Aprobada:** 2026-12-09 (por instrucción del responsable del proyecto)
- **Fecha:** 2026-12-09
- **Fase:** 0 · **Slice:** F0.1
- **Afecta:** acciones PME, planes locales, dashboards, expediente

## Contexto

Las acciones PME y los planes locales manejan presupuesto. La moneda de operación es el peso chileno, que no usa decimales. Guardar dinero en coma flotante produce errores de redondeo acumulativos.

## Decisión

Los montos se almacenan como **entero de pesos chilenos** (`INTEGER`, sin decimales) y se nombran explícitamente, por ejemplo `monto_clp`.

Si en el futuro aparece una segunda moneda, se agrega una columna `moneda` y la conversión se resuelve fuera del registro original; no se cambia el tipo de la columna existente.

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| `FLOAT` / `REAL` | Errores de redondeo al sumar presupuestos. |
| `DECIMAL` genérico | SQLite lo emula; agrega complejidad sin beneficio si no hay decimales. |
| Guardar en centavos | Útil en monedas con decimales, innecesario en CLP y propenso a confusión. |

## Consecuencias

### Positivas

- Sumas exactas en dashboards y expedientes.
- Sin ambigüedad de formato al exportar.

### Costos

- Si se necesita operar en otra moneda, requiere una migración planificada.
- La interfaz debe formatear los miles; no se formatea en el backend.

## Criterios de aceptación

- [ ] Ninguna columna monetaria usa tipo flotante.
- [ ] Los nombres de columna incluyen la moneda.
- [ ] Existe una utilidad de formato de moneda para la interfaz, testeada.
