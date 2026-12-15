---
fecha: 2026-12-15 10:15
autor: paulcitronico
agente: opencode / deepseek-v4.1-flash
fase: 4
slice: T4.4
tipo: feature
resumen: Motor de graficas comparativas en React con filtros y exportacion CSV
---

# Motor de gráficas comparativas en React con filtros y exportación CSV

## Objetivo

Cerrar la Fase 4 con el **motor de gráficas comparativas** en React: visualizar las tres comparativas de T4.3 (estudiante vs. sí mismo, curso vs. curso, nivel vs. nivel) con filtros y exportación, consumiendo la API de solo lectura ya existente.

## Qué se hizo

- **Cliente API** (`features/comparativas/api.ts`): tipos de las respuestas y llamadas a `GET /comparativas/estudiante/{id}`, `/comparativas/cursos` y `/comparativas/niveles`.
- **Gráficas propias en SVG** (`features/comparativas/graficas.tsx`):
  - `GraficaBarras` horizontal para comparar cursos y niveles, con valores sobre/bajo la barra, `<title>` por dato y estado vacío.
  - `GraficaLinea` para la evolución DIA del estudiante con rejilla 0/50/100, puntos con tooltip, leyenda y soporte de datos faltantes.
  - Sin librería externa de gráficas: accesibles (`role="img"`), ligeras y con estilos propios.
- **Exportación CSV** (`features/comparativas/exportar.ts`): separador `;`, BOM UTF-8 para Excel en español, escape de comillas/punto y coma/saltos y descarga vía `Blob`.
- **Pantalla `/comparativas`** (`PaginaComparativas.tsx`):
  - Filtro de **año escolar** global y pestañas para las tres comparativas.
  - **Estudiante vs. sí mismo**: filtros de curso, estudiante e indicador DIA; gráfica de evolución (global y opcionalmente un indicador), variación y tendencia inicial → final, tabla de tramos, notas/asistencia por período de Appoderado con gráfica y tabla, resumen de habilidades y exportación.
  - **Curso vs. curso**: filtros de métrica (DIA global, notas, asistencia, logro en talleres) y hito DIA; barras por curso, tabla completa con los 3 hitos, notas, asistencia, `% de logro` y distribución bajo/medio/alto; exportación.
  - **Nivel vs. nivel**: mismos filtros y gráfica/tabla agrupando por nivel, con lista de cursos; exportación.
  - Estados de carga, vacío y error con `Alerta`.
- **Navegación**: el menú separa ahora **Hitos DIA** (`/dia`) y **Comparativas** (`/comparativas`); estilos nuevos para pestañas, gráficas, leyenda e insignias de tendencia.
- **5 pruebas frontend nuevas (69 en total)**; lógica pura de CSV cubierta con caso de escape.

## Archivos

- `frontend/src/features/comparativas/api.ts`.
- `frontend/src/features/comparativas/exportar.ts`.
- `frontend/src/features/comparativas/graficas.tsx`.
- `frontend/src/features/comparativas/PaginaComparativas.tsx`.
- `frontend/src/features/comparativas/PaginaComparativas.test.tsx`.
- `frontend/src/{App.tsx,shared/componentes/Layout.tsx,estilos.css}`.
- Plan, backlog y estado.

## Decisiones

- **Gráficas SVG propias en vez de biblioteca externa**: no aumenta el bundle ni añade dependencias, permite controlar accesibilidad y estilos, y cubre bien barras y línea de 3 hitos. Si más adelante se necesitan zoom o tooltips flotantes avanzados, se evalúa una librería.
- **CSV en el cliente por comparativa**: cada pestaña exporta lo que el usuario está viendo; `;` y BOM UTF-8 facilitan abrirlo directo en Excel es-CL. PDF/Excel formal queda para el expediente de Fase 6 si se pide.
- **Ruta `/comparativas` separada de `/dia`**: gestión de hitos y motor de gráficas son superficies distintas; el menú queda con dos entradas claras.
- **Filtros por comparativa**: año global; estudiante por curso/estudiante/indicador; cursos y niveles por métrica e hito DIA. La distribución bajo/medio/alto del hito elegido queda visible en la tabla.
- **Datos ausentes sin relleno**: se muestran `—` en tablas y «Sin datos para graficar» en gráficas vacías; nunca se dibuja un cero falso.
- **Los endpoints de T4.3 no cambian**: T4.4 es solo la capa de visualización y exportación.

## Pendientes

- **Fase 4 cerrada** (T4.1-T4.4). Siguiente: **Fase 5** — detallar sus slices y arrancar por **T5.0** (configuración de reglas de alerta).
- Exportación solo CSV; no hay PDF/Excel ni una vista imprimible de las comparativas.
- Gráficas sin zoom ni tooltip flotante (sí tooltip nativo por `<title>` y tablas equivalentes).
- Pendientes heredados: orden de períodos por importación (sin campo fecha), asistencia por período solo en ficha del estudiante, y sin importación DIA por planilla.
- Siguen abiertos F0.6 (Docker), ADR-005, ADR-008 y el Manual de Buenas Prácticas Docentes.

## Verificación

```powershell
# Backend sin cambios en T4.4 (último cierre: 332 pruebas, 92.94%)
cd frontend; npm run test:coverage             # 69 passed · 84.41/77.95/81.25/84.30
npm run typecheck                              # OK
npm run build                                  # OK (463 kB JS / 126 kB gzip)
cd ..; python scripts/verificar_proyecto.py
.\.venv\Scripts\python.exe -m pre_commit run --all-files
```

Prueba manual: en `/comparativas` elegir un año; en «Estudiante vs. sí mismo» seleccionar curso, estudiante y un indicador y exportar CSV; en «Curso vs. curso» cambiar métrica a notas y hito a final, revisar barras/tabla y exportar; repetir en «Nivel vs. nivel» con asistencia; probar un año sin datos para ver los estados vacíos.

## Siguiente paso

Fase 5 — detallar los slices de alertas, psicosocial, convivencia y entrevistas, y comenzar por **T5.0** (reglas de alerta con umbral, tipo, destinatario y activación por año).
