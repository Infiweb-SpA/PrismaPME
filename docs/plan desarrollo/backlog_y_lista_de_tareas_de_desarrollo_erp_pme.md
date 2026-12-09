# Plan de Desarrollo y Lista de Tareas — ERP Gestión PME Escolar

Este documento define el stack, la arquitectura, las entidades base y las tareas ordenadas por fases para construir el sistema desde cero con soporte **On-Premise** y **Nube**.

## Stack y Arquitectura Definidos
- **Backend:** **FastAPI** siguiendo **Clean Architecture** (`domain/`, `application/`, `infrastructure/`, `interfaces/api/`).
- **Base de Datos:** **SQLite** (modo `WAL`, claves foráneas activas y respaldos automatizados) como base principal para operación *on-premise* y despliegues simples en nube, abstraída mediante repositorios/SQLAlchemy para escalar sin fricción.
- **Frontend:** **React** (organizado por módulos de dominio y componentes compartidos) con **gráficas comparativas interactivas** (Estudiante vs. Sí Mismo, Curso A vs. B, y comparativas entre niveles como 5° vs. 8°).
- **Modos de Despliegue:** Configuración unificada por entorno para correr como **servicio local on-premise** en un equipo del establecimiento o **desplegado en nube** (VPS / contenedor).

## Modelo de Datos Core (Entidades Principales)
1. **Núcleo, Seguridad y Despliegue:** `establecimientos`, `usuarios`, `roles`, `permisos`, `usuario_rol_establecimiento`, `tokens_acceso_publico`, `audit_logs`, `respaldos_sistema`.
2. **Marco PME y Planes Locales:** `dimensiones`, `subdimensiones`, `estandares_indicativos` (34 estándares), `pme_anual`, `pme_estandares_seleccionados`, `pme_acciones`, `manual_buenas_practicas`, `planes_locales`, `reuniones_gestion`, `reunion_asistentes_firmas`, `reunion_acuerdos`.
3. **Académico, DIA y Appoderado:** `cursos`, `estudiantes`, `apoderados`, `estudiante_apoderado`, `hitos_dia` (`INICIAL`, `INTERMEDIO`, `FINAL`), `ingestas_appoderado`, `registros_academicos`, `resultados_dia`.
4. **Talleres, Salidas y Validación UTP:** `talleres_salidas`, `instrumentos_evaluacion` (`CHECKLIST` | `RUBRICA`, estado UTP), `evaluaciones_habilidades`, `asistencia_talleres_salidas`.
5. **Alertas, Psicosocial, Convivencia y Entrevistas:** `reglas_alerta`, `alertas_generadas`, `derivaciones_psicosociales`, `convivencia_registros` (`FORMATIVA_REPARADORA` | `DISCIPLINARIA`), `entrevistas_apoderados`.
6. **Evidencias:** `evidencias_documentales`.

## Lista de Tareas de Desarrollo por Fases

### FASE 1: Base Clean Architecture, SQLite/Nube, Roles y Accesos Públicos
- [ ] **T1.1:** Estructurar proyecto backend en **FastAPI** con capas `domain/`, `application/`, `infrastructure/` e `interfaces/api/`, configurando **SQLite** (`PRAGMA journal_mode=WAL`, `PRAGMA foreign_keys=ON`), migraciones y `audit_logs`.
- [ ] **T1.2:** Configurar perfiles de despliegue por entorno (`.env` / variables) para **modo On-Premise** (servicio local + respaldo automático de `.sqlite` y archivos) y **modo Nube** (host/puerto/HTTPS/respaldos remotos).
- [ ] **T1.3:** Implementar autenticación, arquitectura multi-establecimiento y motor **RBAC** (Admin/Sostenedor, Director, UTP, Docente/Profesor Jefe, Psicosocial/Convivencia).
- [ ] **T1.4:** Construir **Servicio de Accesos Públicos (Sin Rol)** con tokens temporales firmados y QR:
  - Asistencia de alumnos en salidas pedagógicas/talleres.
  - Firma de asistencia en reuniones de planes locales.
  - Firma digital de apoderados en entrevistas (en pantalla o mediante enlace).

### FASE 2: Catálogo de Estándares, Selección PME y Planes Locales
- [ ] **T2.1:** Cargar catálogo de los **34 Estándares Indicativos de Desempeño** (4 dimensiones, 12 subdimensiones) y el catálogo base del **Manual de Buenas Prácticas Docentes**.
- [ ] **T2.2:** Desarrollar **Selección Anual PME** para que el establecimiento elija qué estándares e indicadores priorizará y evaluará en el año.
- [ ] **T2.3:** Desarrollar CRUD de **Acciones PME** (metas, responsables, plazos, presupuesto y evidencias requeridas).
- [ ] **T2.4:** Desarrollar **Planes Locales y Reuniones de Gestión** con registro de decisiones/acuerdos y firma de asistencia vía QR.

### FASE 3: Talleres, Salidas Pedagógicas, Checklists/Rúbricas y Validación UTP
- [ ] **T3.1:** Crear gestión de **Talleres y Salidas Pedagógicas** vinculados a Acciones PME.
- [ ] **T3.2:** Desarrollar constructor de **Listas de Cotejo / Checklists cuantificables y Rúbricas** para medir habilidades observables.
- [ ] **T3.3:** Implementar **Flujo de Validación UTP** (`BORRADOR` → `EN_REVISION` → `OBSERVADO` / `VALIDADO`).
- [ ] **T3.4:** Crear interfaz de registro de asistencia (incluyendo check-in QR) y evaluación por habilidades con cálculo automático de `% de logro`.

### FASE 4: Ingesta Appoderado (CSV/XLSX), 3 Hitos DIA y Gráficas Comparativas
- [ ] **T4.1:** Construir **Importador CSV/XLSX de *Appoderado*** con mapeo flexible de columnas, plantillas reutilizables y previsualización/validación previa a guardar.
- [ ] **T4.2:** Implementar gestión de los **3 Hitos Anuales DIA** (*Inicial*, *Intermedio*, *Final*) por estudiante y por curso.
- [ ] **T4.3:** Desarrollar en **React** el **Motor de Gráficas Comparativas** con soporte para:
  - **Estudiante vs. Sí Mismo** (evolución longitudinal entre hitos/períodos).
  - **Curso vs. Curso** (ej. 8°A vs. 8°B).
  - **Nivel / Ciclo vs. Nivel / Ciclo** (ej. 5° Básico vs. 8° Básico).

### FASE 5: Motor de Alertas, Derivación Psicosocial, Convivencia Formativa y Entrevistas
- [ ] **T5.1:** Implementar **Motor de Reglas y Alertas Automáticas** sobre cargas de *Appoderado*, hitos DIA, habilidades y convivencia, vinculando sugerencias del *Manual de Buenas Prácticas Docentes*.
- [ ] **T5.2:** Implementar **Derivación y Seguimiento Psicosocial** con resguardo de información confidencial.
- [ ] **T5.3:** Implementar **Convivencia Formativa y Medidas Reparadoras** (ej. actividades formativas/charlas supervisadas hacia cursos menores) y su seguimiento.
- [ ] **T5.4:** Implementar **Libro Digital de Entrevistas con Apoderados** con compromisos, fechas de seguimiento y firma digital presencial o por enlace.

### FASE 6: Repositorio de Evidencias, Dashboards y Expediente de Cumplimiento
- [ ] **T6.1:** Construir **Repositorio Central de Evidencias** (actas firmadas, firmas QR, instrumentos validados, respaldos y hash de integridad).
- [ ] **T6.2:** Desarrollar **Dashboards por Rol** en React con indicadores PME, estado de alertas y comparativas clave.
- [ ] **T6.3:** Construir **Generador de Expediente de Cumplimiento PME (PDF + ZIP)** para revisión directiva, rendición y fiscalización.