# Especificación Funcional, Arquitectura y Despliegue — ERP Gestión PME y Acompañamiento Escolar

## 1. Visión General del Sistema
Sistema integral tipo ERP diseñado desde cero para establecimientos educacionales (liceos y colegios) que articula la gestión estratégica institucional (PEI, Estándares Indicativos de Desempeño, PME y Planes Locales) con la operación diaria en aula/talleres, evaluación diagnóstica por hitos (DIA), convivencia formativa, entrevistas con apoderados, analítica comparativa y trazabilidad documental para auditorías y fiscalización.

---

## 2. Arquitectura de Software y Estrategia de Despliegue (On-Premise + Nube)

### 2.1 Arquitectura del Código (Clean Architecture / Hexagonal Pragmática)
El sistema se construye bajo **Clean Architecture** para mantener el dominio de negocio aislado de frameworks, bases de datos y proveedores de infraestructura:
- **`domain/` (Núcleo):** Entidades, reglas de negocio, cálculo de hitos/comparativas, reglas de alertas y contratos (interfaces) de repositorios/servicios externos.
- **`application/` (Casos de Uso):** Orquestación de flujos (ingesta CSV/XLSX de *Appoderado*, evaluación de reglas, validación UTP, generación de reportes comparativos, firmas/entrevistas, exportación de evidencias).
- **`infrastructure/` (Adaptadores Técnicos):** Implementación de persistencia con SQLAlchemy, parsers de CSV/XLSX, generadores de PDF/ZIP, servicios de QR/tokens y clientes de almacenamiento/notificación.
- **`interfaces/api/` (Presentación / Entrada):** Routers de **FastAPI**, esquemas Pydantic, autenticación/RBAC y endpoints públicos temporales (sin rol).
- **Frontend en React:** Organizado por dominios (`features/*`) y componentes compartidos (`shared/*`), consumiendo la API REST y renderizando **gráficas comparativas interactivas**.

### 2.2 Modo Dual: On-Premise y Nube
El sistema soporta ambos modos de operación mediante configuración por entorno (`.env` / variables de entorno) y contenedores o scripts de servicio:
1. **Modo On-Premise (Equipo / Servidor Local del Establecimiento):**
   - Ideal cuando el cliente requiere operar en un equipo propio dentro del liceo como servicio local.
   - Utiliza **SQLite** (en modo `WAL`, claves foráneas activas y respaldos periódicos automatizados del archivo de base de datos) y almacenamiento local de archivos/evidencias.
2. **Modo Nube (Servidor VPS / Cloud):**
   - Ideal para acceso remoto desde cualquier lugar, disponibilidad continua, respaldo externo automatizado y operación de enlaces públicos de firma/asistencia sin depender de que un PC local esté encendido.
   - Mantiene la misma base de código y arquitectura; puede operar con SQLite (en instancias dedicadas simples) o migrar su capa de persistencia vía SQLAlchemy/repositorios si el volumen o concurrencia lo exige.

---

## 3. Arquitectura de Roles, Permisos y Accesos Sin Rol

### 3.1 Matriz de Roles (RBAC - Role-Based Access Control)
Soporta uno o múltiples establecimientos con permisos granulares (`leer`, `crear`, `editar`, `validar`, `eliminar`, `exportar`):

1. **SuperAdmin / Sostenedor:** Gestiona establecimientos, configuración institucional, presupuestos globales y catálogos maestros.
2. **Director / Equipo Directivo:** Selecciona los estándares PME priorizados del año, aprueba el PME y Planes Locales, revisa comparativas y expedientes de cumplimiento.
3. **UTP / Equipo Técnico-Pedagógico:** Revisa y **valida** metodologías, rúbricas y listas de cotejo; gestiona cargas de *Appoderado*, hitos DIA y reglas de alertas.
4. **Docente / Profesor Jefe / Monitor de Taller:** Propone talleres/salidas y sus instrumentos, evalúa habilidades (checklists/rúbricas), registra asistencia y (*Profesor Jefe*) gestiona entrevistas con apoderados.
5. **Equipo Psicosocial / Convivencia (Psicólogo, Orientador, Encargado de Convivencia):** Gestiona derivaciones, fichas confidenciales de seguimiento y medidas formativas/reparadoras.

### 3.2 Módulo de Acceso Público / Sin Rol (Vía Token Temporal, Enlace Único o Código QR)
Para interacciones puntuales sin crear cuentas de usuario:
1. **Asistencia en Salidas Pedagógicas / Talleres (Estudiantes):** QR o enlace con PIN/token temporal de sesión para registrar presencia de alumnos, con cierre y validación del docente.
2. **Firma de Asistencia en Reuniones de Planes Locales:** QR de reunión donde los asistentes registran RUN + firma en pantalla para integrarse al acta.
3. **Firma y Toma de Conocimiento en Libro de Entrevistas (Apoderados):** Firma táctil presencial en dispositivo o mediante enlace temporal seguro para revisar acuerdos y firmar.

---

## 4. Motor de Reportes y Gráficas Comparativas
El módulo analítico está diseñado para responder comparaciones claras sobre notas/asistencia (*Appoderado*), puntajes/indicadores de los **3 hitos DIA** (*Inicial*, *Intermedio*, *Final*), logro de rúbricas/checklists de talleres y registros de convivencia:
1. **Estudiante vs. Sí Mismo (Progreso Longitudinal):** Evolución del mismo estudiante entre Hito 1, Hito 2 y Hito 3 (y períodos/meses), evidenciando avances, caídas o brechas individuales.
2. **Curso vs. Curso (ej. 8°A vs. 8°B):** Comparación de promedios, distribución de logros, asistencia, alertas y medidas formativas entre cursos paralelos.
3. **Nivel / Ciclo vs. Nivel / Ciclo (ej. 5° Básico vs. 8° Básico):** Comparación transversal entre distintos niveles o ciclos educativos para detectar brechas o comportamientos diferenciados.

---

## 5. Flujos Operativos Principales

### Flujo 1: Selección Anual de Estándares PME, Acciones y Planes Locales
1. Catálogo precargado de los **34 Estándares Indicativos de Desempeño** (4 Dimensiones, 12 Subdimensiones).
2. Selección anual por parte del establecimiento de un subconjunto priorizado de estándares/indicadores a evaluar y trabajar en el año.
3. Definición de **Acciones PME** (metas, responsables, plazos, presupuesto, evidencias) y **Planes Locales** con reuniones, acuerdos y firmas de asistencia vía QR.

### Flujo 2: Validación UTP, Talleres/Salidas y Evaluación por Habilidades
1. Docentes registran talleres/salidas y diseñan **listas de cotejo / checklists cuantificables** o **rúbricas** vinculadas a habilidades/competencias.
2. **UTP** revisa y valida los instrumentos antes o durante su uso oficial.
3. La evaluación en talleres/salidas calcula `% de logro` (y equivalencia referencial si aplica), separando el logro de la habilidad práctica de las notas regulares de asignaturas.

### Flujo 3: Ingesta desde Appoderado (CSV/XLSX) y 3 Hitos DIA
1. Importación de archivos `.csv` o `.xlsx` desde *Appoderado* con mapeo flexible de columnas, previsualización y validación de datos.
2. Organización en **3 hitos anuales del DIA** (*Inicial*, *Intermedio*, *Final*) para comparar progreso individual y por curso en cada corte.

### Flujo 4: Motor de Reglas, Derivaciones, Convivencia Formativa y Entrevistas
1. Cruce automático por hito y carga de datos para generar alertas:
   - **Brecha académica / habilidad:** sugiere estrategias del *Manual de Buenas Prácticas Docentes* y refuerzo/taller.
   - **Derivación psicosocial:** genera solicitud de derivación a psicología/apoyo (resguardando privacidad clínica).
   - **Convivencia formativa:** promueve medidas formativas/reparadoras supervisadas (por ejemplo, charlas guiadas de estudiantes de media hacia cursos menores) en reemplazo o complemento de medidas meramente punitivas.
2. **Libro Digital de Entrevistas con Apoderados:** registra acuerdos, compromisos y fechas de seguimiento con firma digital presencial o por enlace.

### Flujo 5: Repositorio de Evidencias y Expediente de Cumplimiento
Centraliza actas, firmas QR, instrumentos validados, asistencias, respaldos y comparativas en un expediente exportable para gestión directiva, rendición de cuentas y fiscalización.
