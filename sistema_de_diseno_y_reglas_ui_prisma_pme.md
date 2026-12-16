# Sistema de Diseño y Reglas UI - Prisma PME (ESTRICTO)

Este documento define las reglas visuales, de layout y responsividad para todas las vistas del sistema **Prisma PME**. El agente debe leer este archivo antes de generar o modificar cualquier componente de interfaz.

## 1. Stack Técnico y Reglas de Estilo
- **Framework CSS:** Tailwind CSS (compatible con v3 y v4).
- **Iconografía:** `lucide-react` exclusivamente (tamaño estándar `w-4 h-4` en navegación/botones, `w-5 h-5` en encabezados de tarjetas).
- **Prohibiciones:** No usar estilos en línea (`style={{...}}`), no usar colores arbitrarios fuera de esta paleta y no crear componentes base desde cero si ya existen en el proyecto.

---

## 2. Estructura de Layout y Responsividad (Mobile-First)
El sistema utiliza un layout de **Aplicación SaaS con Sidebar Fijo** en escritorio y menú colapsable en móvil:

- **Contenedor Principal:** `min-h-screen flex bg-[#F8FAFC] text-slate-900`
- **Sidebar Izquierdo (Navegación):**
  - **Escritorio (`lg:`):** Fijo a la izquierda, ancho exacto `w-64` (256px), altura completa `h-screen sticky top-0`, fondo oscuro `bg-[#0F172A]` (Slate 900).
  - **Móvil/Tablet (`< lg`):** Oculto por defecto (`hidden lg:flex`). Debe abrirse mediante un Drawer/Menú hamburguesa desde el Header superior.
- **Top Header (Barra Superior):**
  - Altura `h-16`, fondo `bg-white`, borde inferior `border-b border-slate-200`, `px-4 lg:px-8`, `flex items-center justify-between gap-4`.
  - Contiene: Botón menú móvil (`lg:hidden`), selector de establecimiento, badge de año lectivo, badge de estado, buscador global (`hidden md:flex`) y perfil de usuario.
- **Área de Contenido Principal:**
  - `flex-1 flex flex-col min-w-0`
  - Contenedor interno: `p-4 md:p-6 lg:p-8 max-w-[1600px] w-full mx-auto space-y-6`.

---

## 3. Paleta de Colores Exacta

### Superficies y Fondos
- **Fondo general (Canvas):** `bg-[#F8FAFC]` (`slate-50`)
- **Tarjetas y Contenedores (Cards):** `bg-white`
- **Sidebar:** `bg-[#0F172A]` (`slate-900`)
- **Tarjeta contexto institucional (dentro del Sidebar):** `bg-[#1E293B]` (`slate-800`) con borde `border-slate-700/50`
- **Tooltips oscuros:** `bg-[#0F172A] text-white`

### Color Primario (Marca y Acciones)
- **Botón / Item activo en Sidebar:** `bg-[#2563EB] text-white` (`blue-600`)
- **Hover primario:** `hover:bg-[#1D4ED8]` (`blue-700`)
- **Acentos suaves (iconos en pasos):** `bg-blue-50 text-[#2563EB]`

### Bordes y Divisores
- **Borde estándar de tarjetas e inputs:** `border border-slate-200` (`#E2E8F0`)
- **Divisores internos del Sidebar:** `border-slate-800`

### Textos
- **Títulos principales (H1):** `text-slate-900` (`#0F172A`)
- **Subtítulos / Títulos de sección (H2):** `text-slate-800` (`#1E293B`)
- **Texto secundario / Descripciones:** `text-slate-500` (`#64748B`)
- **Texto inactivo en Sidebar:** `text-slate-400 hover:text-white hover:bg-slate-800/60`

### Escala Semántica DIA y Estados
- **Cumplidor / Activo / Positivo:** `bg-[#10B981]` (`emerald-500`) | Badge suave: `bg-emerald-50 text-emerald-700 border-emerald-200`
- **Suficiente / Secundario:** `bg-[#38BDF8]` (`sky-400`)
- **Logrado / Advertencia / En proceso:** `bg-[#F59E0B]` (`amber-500`)
- **Insuficiente / Alerta Crítica:** `bg-[#EF4444]` (`red-500`) | Texto de alerta KPI: `text-[#DC2626]` (`red-600`)

---

## 4. Tipografía y Jerarquía
- **Familia:** Inter / Plus Jakarta Sans (`font-sans antialiased`).
- **H1 (Título de vista):** `text-xl md:text-2xl font-bold tracking-tight text-slate-900`
- **Subtítulo de vista:** `text-sm text-slate-500 mt-1`
- **H2 (Título de sección/tarjeta):** `text-base font-semibold text-slate-900`
- **Cifras KPI (Números grandes):** `text-2xl md:text-3xl font-bold tracking-tight text-slate-900`
- **Micro-etiquetas / Subtextos de KPI:** `text-xs text-slate-500`

---

## 5. Componentes Estándar y Espaciado

### Tarjetas (Cards)
Todas las tarjetas de contenido, KPIs o gráficos deben usar esta estructura base:
`bg-white rounded-xl border border-slate-200 p-5 md:p-6 shadow-xs`

### Grids Responsivos (Obligatorio para evitar desbordes)
- **Tarjetas KPI (4 columnas en escritorio):**
  `grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4`
- **Flujo de pasos (3 columnas en escritorio):**
  `grid grid-cols-1 lg:grid-cols-3 gap-4 items-center`
- **Sección de Gráficos / Tablas divididas (2 columnas en escritorio):**
  `grid grid-cols-1 lg:grid-cols-2 gap-6`

### Elementos de Formulario y Controles
- **Inputs / Selectores / Buscador:** `h-9 px-3 rounded-lg border border-slate-200 bg-white text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-600`
- **Badges de estado (ej. ACTIVO):** `inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 border border-emerald-200`
- **Tablas de datos:** Deben ir siempre envueltas en `<div className="overflow-x-auto">` para garantizar scroll horizontal en móviles sin romper el ancho de la pantalla.
