# Arquitectura de Módulos, Roles Dinámicos y Niveles de Permiso

## 1. Modelo de Control de Acceso (RBAC + Contexto)

El sistema **Prisma PME** separa estrictamente la **administración de seguridad** de la **operación pedagógica y administrativa**. Todo acceso está gobernado por cuatro reglas fundamentales:

1. **Contexto Obligatorio en Sesión:** Ningún usuario operativo puede ingresar sin seleccionar un **Establecimiento** y un **Año Lectivo**. Todas las consultas filtran por `establecimiento_id` y `anio_escolar_id`.
2. **Niveles de Permiso Granulares por Módulo (`0`, `1`, `2`):**
   * **Nivel `0` (Sin Acceso):** El módulo no se renderiza en la barra lateral ni en accesos directos. Cualquier petición HTTP directa a sus rutas retorna `403 Forbidden`.
   * **Nivel `1` (Lectura y Exportación):** Permite visualizar listados, fichas, paneles comparativos y **descargar reportes/evidencias** (PDF/CSV/Excel). Todos los botones de creación, edición, importación o eliminación permanecen ocultos y bloqueados en el backend.
   * **Nivel `2` (Lectura y Escritura):** Habilita todas las capacidades del Nivel `1` más la creación, edición, importación de archivos, validación y registro de datos dentro del módulo.
3. **Regla de Año Cerrado:** Cuando el Año Lectivo seleccionado tiene estado `CERRADO`, el sistema degrada temporalmente todos los permisos de nivel `2` a nivel `1` para garantizar la integridad histórica.
4. **Aislamiento del Super Admin:** El rol `Super Admin` tiene acceso exclusivo al módulo de **Administración de Accesos y Roles**, y tiene nivel `0` en todos los módulos operativos escolares.

---

## 2. Catálogo Oficial de Módulos del Sistema

| Código Módulo | Nombre en Barra Lateral | Descripción Funcional | Operaciones Nivel `1` | Operaciones Nivel `2` |
| :--- | :--- | :--- | :--- | :--- |
| `ADMIN_RBAC` | **Accesos y Roles** | Creación de usuarios, asignación a establecimientos, creación de roles personalizados y matriz `0/1/2`. | *(Exclusivo Super Admin)* | Crear/editar usuarios, roles, establecimientos, años y asignar niveles `0/1/2` por módulo. |
| `NOMINA` | **Nómina (Appoderado)** | Gestión de cursos, estudiantes y apoderados alimentada exclusivamente desde archivos exportados de *Appoderado* (sin alta manual). | Listar y filtrar cursos, alumnos, matrículas SEP y apoderados; exportar nómina filtrada. | Subir/sincronizar exportaciones de *Appoderado*, revisar logs de carga y corregir vinculaciones. |
| `EVALUAR_PME` | **Evaluar (PME)** | Flujo guiado en 2 pasos: selección anual de los **58 Estándares** (D.S. 27/2020) y despliegue de **Acciones PME**, recursos SEP y **Buenas Prácticas Docentes**. | Ver estándares seleccionados del año, acciones PME, buenas prácticas asociadas y exportar plan. | Seleccionar/desmarcar estándares del año, crear/editar acciones PME, metas, presupuesto SEP y vincular buenas prácticas. |
| `DIA_HITOS` | **DIA y Hitos** | Gestión de los 3 hitos anuales (*Diagnóstico*, *Monitoreo Intermedio*, *Cierre*) en áreas Académica y Socioemocional, habilidades y escala de tramos. | Consultar resultados por hito, curso y estudiante; visualizar tramos de logro y descargar reportes DIA. | Configurar hitos y rangos de escala, importar/registrar resultados y habilidades por estudiante/curso. |
| `PLANES_LOCALES` | **Planes Locales y Actas** | Planificación local, agenda de reuniones (regla inicial: días miércoles), control de asistencia con firma, acuerdos y emisión de Actas al Plan Estratégico. | Consultar planes locales, calendario de reuniones, asistentes y descargar Actas en PDF. | Crear planes locales, agendar reuniones (miércoles), registrar asistencia/firmas, redactar acuerdos y emitir Actas. |
| `TALLERES_EVAL` | **Talleres e Instrumentos** | Ejecución de talleres y salidas pedagógicas vinculadas a acciones PME, validación de instrumentos y medición de notas/habilidades. | Ver talleres/salidas, instrumentos, asistencia y resultados de logro; exportar planillas. | Crear talleres/salidas, subir instrumentos, validar instrumentos (UTP), registrar asistencia y notas/habilidades. |
| `REPORTES_COMP` | **Reportes y Comparativas** | Analítica longitudinal (alumno vs. sí mismo), comparativas curso vs. curso, impacto en estándares PME, repositorio de evidencias y bitácora. | Visualizar tableros comparativos, consultar evidencias y descargar informes consolidados. | Cargar/certificar evidencias institucionales, cerrar informes oficiales de período y auditar descargas. |

---

## 3. Gestión de Roles Dinámicos (Creación y Personalización)

El sistema **no utiliza roles rígidos en el código**. En su lugar, implementa un gestor de perfiles que permite al **Super Admin** adaptar la plataforma a la realidad de cada colegio o corporación educacional:

### Capacidades del Gestor de Roles (`/admin/roles`)
1. **Creación de Roles Personalizados:** El Super Admin puede crear nuevos roles (ej. *"Coordinador SEP"*, *"Encargado CRA"*, *"Inspector General"*, *"Jefe de Departamento"*) ingresando nombre, descripción y estado activo.
2. **Clonación de Plantillas:** Permite duplicar un rol base existente y ajustar únicamente los niveles `0`, `1` o `2` de los módulos necesarios.
3. **Matriz de Asignación Granular:** Pantalla de matriz donde cada fila es un módulo del sistema y cada columna permite seleccionar `0 (Sin acceso)`, `1 (Lectura/Exportación)` o `2 (Lectura/Escritura)`.
4. **Asignación Multi-Establecimiento:** Un usuario puede tener asignado el rol `UTP` en el Establecimiento A y el rol `Docente` en el Establecimiento B; al iniciar sesión, el sistema aplica automáticamente la matriz correspondiente al establecimiento elegido.

---

## 4. Matriz Recomendada de Permisos por Rol Base

La siguiente tabla define la configuración recomendada que se precarga como plantilla inicial en el sistema (totalmente editable por el Super Admin):

| Módulo del Sistema | Super Admin | Sostenedor | Director / Eq. Directivo | UTP | Docente / Prof. Jefe | Convivencia / Psicosocial | Coordinador SEP *(Ejemplo Rol Custom)* |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Accesos y Roles (`ADMIN_RBAC`)** | **`2`** | `0` | `0` | `0` | `0` | `0` | `0` |
| **Nómina Appoderado (`NOMINA`)** | `0` | `1` | `1` | **`2`** | `1` | `1` | `1` |
| **Evaluar PME (`EVALUAR_PME`)** | `0` | **`2`** | **`2`** | **`2`** | `1` | `1` | **`2`** |
| **DIA y Hitos (`DIA_HITOS`)** | `0` | `1` | `1` | **`2`** | **`2`** | `1` | `1` |
| **Planes Locales y Actas (`PLANES_LOCALES`)** | `0` | `1` | **`2`** | **`2`** | `1` | **`2`** | `1` |
| **Talleres e Instrumentos (`TALLERES_EVAL`)** | `0` | `1` | `1` | **`2`** | **`2`** | `1` | `1` |
| **Reportes y Comparativas (`REPORTES_COMP`)** | `0` | `1` | **`2`** | **`2`** | `1` | `1` | `1` |

### Detalle del Alcance por Perfil

* **Super Admin (`ADMIN_RBAC = 2`, resto `0`):**
  * Configura la estructura institucional (establecimientos, años lectivos), crea cuentas de usuario, diseña roles personalizados y asigna niveles `0/1/2`. No visualiza datos sensibles de estudiantes ni operación pedagógica.
* **Sostenedor:**
  * Supervisa la estrategia global, aprueba/edita acciones y presupuesto SEP en `EVALUAR_PME` (`2`), y monitorea resultados consolidados en modo lectura/descarga (`1`) en el resto de los módulos.
* **Director / Equipo Directivo:**
  * Lidera la selección de los 58 estándares y acciones del PME (`2`), conduce los Planes Locales y firma de Actas (`2`), y emite/certifica reportes oficiales (`2`). Consulta nómina, talleres y resultados DIA (`1`).
* **UTP (Unidad Técnico-Pedagógica):**
  * Es el motor operativo técnico: importa actualizaciones de *Appoderado* (`2`), gestiona la selección de estándares y vinculación con Buenas Prácticas Docentes (`2`), administra los 3 hitos del DIA (`2`), valida instrumentos de evaluación (`2`) y emite reportes pedagógicos (`2`).
* **Docente / Profesor Jefe:**
  * Consulta la nómina de sus cursos (`1`), consulta los estándares y buenas prácticas definidas para el año (`1`), registra resultados/habilidades en sus evaluaciones DIA (`2`) y gestiona asistencia y notas/habilidades de los talleres o salidas a su cargo (`2`).
* **Convivencia Escolar / Dupla Psicosocial:**
  * Consulta nómina y apoderados (`1`), revisa resultados socioemocionales del DIA (`1`) y lidera Planes Locales, reuniones de miércoles y Actas de acuerdos formativos/convivenciales (`2`).
* **Coordinador SEP *(Ejemplo de rol creado desde el gestor)*:**
  * Muestra cómo crear un rol específico con permiso `2` en `EVALUAR_PME` (para gestionar acciones y recursos SEP) y permiso `1` en el resto de los módulos para auditar asistencia a talleres, nómina prioritaria y resultados DIA sin alterar registros pedagógicos.