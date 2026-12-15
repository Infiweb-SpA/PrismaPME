"""Catálogo de roles y permisos (documento de arquitectura §3.1).

Es conocimiento de dominio puro: qué rol puede hacer qué. La persistencia y la
verificación viven en la capa de aplicación.
"""

from __future__ import annotations

from enum import StrEnum


class RolSistema(StrEnum):
    SOSTENEDOR = "SOSTENEDOR"
    DIRECTOR = "DIRECTOR"
    UTP = "UTP"
    DOCENTE = "DOCENTE"
    PSICOSOCIAL = "PSICOSOCIAL"


DESCRIPCIONES_ROL: dict[RolSistema, str] = {
    RolSistema.SOSTENEDOR: "Gestiona establecimientos, configuración y presupuestos globales",
    RolSistema.DIRECTOR: "Aprueba PME y planes locales, revisa comparativas y expedientes",
    RolSistema.UTP: "Valida instrumentos, gestiona hitos DIA y reglas de alertas",
    RolSistema.DOCENTE: "Registra talleres, asistencia, evaluaciones y entrevistas",
    RolSistema.PSICOSOCIAL: "Gestiona derivaciones, fichas confidenciales y convivencia",
}

# Código -> descripción. El código es `recurso.accion`.
PERMISOS: dict[str, str] = {
    "nucleo.leer": "Ver establecimientos y años escolares",
    "nucleo.crear": "Crear establecimientos y años escolares",
    "nucleo.editar": "Editar años escolares y cambiar su estado",
    "usuarios.leer": "Ver usuarios y sus roles",
    "usuarios.administrar": "Asignar y revocar roles",
    "pme.leer": "Ver estándares, PME y planes locales",
    "pme.editar": "Crear y editar acciones PME y planes locales",
    "pme.validar": "Aprobar PME y planes locales",
    "academico.leer": "Ver cursos, estudiantes y notas",
    "academico.editar": "Gestionar cursos, estudiantes y apoderados",
    "academico.importar": "Importar datos de Appoderado",
    "talleres.leer": "Ver talleres y salidas",
    "talleres.editar": "Crear talleres e instrumentos de evaluación",
    "talleres.validar": "Validar instrumentos (UTP)",
    "alertas.leer": "Ver reglas y alertas",
    "alertas.editar": "Configurar reglas de alerta",
    "convivencia.leer": "Ver registros de convivencia",
    "convivencia.editar": "Registrar medidas formativas y reparadoras",
    "psicosocial.leer": "Ver derivaciones y fichas confidenciales",
    "psicosocial.editar": "Gestionar derivaciones y seguimiento",
    "evidencias.leer": "Ver el repositorio de evidencias",
    "evidencias.exportar": "Exportar expedientes y respaldos",
    "auditoria.leer": "Consultar el registro de auditoría",
    "accesos.leer": "Ver enlaces públicos y sus registros",
    "accesos.administrar": "Crear, cerrar y revocar enlaces públicos",
}

_TODOS = frozenset(PERMISOS)

MATRIZ_PERMISOS: dict[RolSistema, frozenset[str]] = {
    RolSistema.SOSTENEDOR: _TODOS,
    RolSistema.DIRECTOR: frozenset(
        {
            "nucleo.leer",
            "nucleo.editar",
            "usuarios.leer",
            "pme.leer",
            "pme.editar",
            "pme.validar",
            "academico.leer",
            "academico.editar",
            "talleres.leer",
            "alertas.leer",
            "convivencia.leer",
            "evidencias.leer",
            "evidencias.exportar",
            "auditoria.leer",
            "accesos.leer",
            "accesos.administrar",
        }
    ),
    RolSistema.UTP: frozenset(
        {
            "nucleo.leer",
            "pme.leer",
            "pme.editar",
            "pme.validar",
            "academico.leer",
            "academico.editar",
            "academico.importar",
            "talleres.leer",
            "talleres.validar",
            "alertas.leer",
            "alertas.editar",
            "evidencias.leer",
            "accesos.leer",
        }
    ),
    RolSistema.DOCENTE: frozenset(
        {
            "nucleo.leer",
            "academico.leer",
            "talleres.leer",
            "talleres.editar",
            "alertas.leer",
            "convivencia.leer",
            "convivencia.editar",
            "evidencias.leer",
            "accesos.leer",
            "accesos.administrar",
        }
    ),
    RolSistema.PSICOSOCIAL: frozenset(
        {
            "nucleo.leer",
            "alertas.leer",
            "convivencia.leer",
            "convivencia.editar",
            "psicosocial.leer",
            "psicosocial.editar",
            "evidencias.leer",
            "accesos.leer",
            "accesos.administrar",
        }
    ),
}
