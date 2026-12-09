# ADR-008 — Datos sensibles de menores

- **Estado:** Propuesta — **requiere validación de negocio y legal**
- **Fecha:** 2026-12-09
- **Fase:** 0 · **Slice:** F0.1
- **Afecta:** T5.2 (derivaciones psicosociales), T5.3 (convivencia), T5.4 (entrevistas), T6.1 (evidencias), audit log

## Contexto

El sistema almacena información de estudiantes menores de edad y, en el módulo psicosocial, fichas de seguimiento con carácter clínico. El acceso a esa información no puede ser equivalente al de notas o asistencia: un docente no debe ver una derivación a psicología.

## Decisión

Tratamiento de datos sensibles en tres capas:

1. **Acceso por campo:** la información clínica y de convivencia vive en tablas separadas con permisos propios; no se expone en listados generales.
2. **Auditoría de lectura:** el audit log registra quién consultó una ficha sensible, no solo quién la modificó.
3. **Cifrado en reposo** de los campos de texto libre del módulo psicosocial, con clave fuera de la base.

Además: retención definida por tipo de registro, consentimiento del apoderado documentado y minimización (no se guarda más de lo necesario).

## Alternativas consideradas

| Alternativa | Por qué se descarta |
|---|---|
| Un solo permiso "ver todo" para el equipo directivo | Contradice la confidencialidad clínica y expone al establecimiento. |
| Cifrar la base completa | Imposible de operar con búsquedas y reportes; y no resuelve el acceso por rol. |
| No auditar lecturas | No permite detectar ni acreditar accesos indebidos. |

## Consecuencias

### Positivas

- Reduce el riesgo legal y reputacional del establecimiento.
- Permite demostrar control ante una fiscalización.

### Costos

- Consultas y reportes del módulo psicosocial son más complejos.
- Las claves de cifrado deben gestionarse fuera del repositorio y del respaldo de base.
- La rotación de claves requiere procedimiento propio.

## Criterios de aceptación

- [ ] Ningún endpoint general devuelve campos clínicos.
- [ ] Toda lectura de ficha sensible queda auditada.
- [ ] Los campos de texto libre del módulo están cifrados en reposo.
- [ ] Existe una política de retención escrita y aplicada.

## Preguntas abiertas para negocio y legal

1. ¿Qué marco normativo de protección de datos personales aplica y qué obligaciones concretas impone al establecimiento?
2. ¿Cuánto tiempo se conservan las fichas psicosociales y quién puede solicitar su eliminación?
3. ¿Se requiere consentimiento explícito del apoderado para el registro de derivaciones?
