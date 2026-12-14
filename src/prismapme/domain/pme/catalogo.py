"""Catálogo oficial de Estándares Indicativos de Desempeño (T2.1).

Fuente: ``docs/articles-207508_estandar.pdf`` — Decreto Supremo de Educación
N° 27/2020, MINEDUC 2021. El documento contiene **58 estándares** (no 34, como
decía el borrador inicial del plan) agrupados en 4 dimensiones y 12
subdimensiones. Cada estándar guarda la página física del PDF donde aparece su
enunciado.

Este módulo es la copia canónica usada para sembrar y validar. La migración
`0011` lleva su propia copia literal para ser una instantánea independiente.
"""

from __future__ import annotations

from dataclasses import dataclass

FUENTE_DOCUMENTO = (
    "Decreto Supremo de Educación N° 27/2020 — Estándares Indicativos de "
    "Desempeño para los Establecimientos Educacionales y sus Sostenedores "
    "(MINEDUC, 2021)"
)
FUENTE_ARCHIVO = "docs/articles-207508_estandar.pdf"

TOTAL_ESTANDARES = 58
TOTAL_DIMENSIONES = 4
TOTAL_SUBDIMENSIONES = 12


@dataclass(frozen=True)
class SubdimensionFuente:
    numero: int
    nombre: str
    # (codigo, enunciado, pagina fisica del PDF)
    estandares: tuple[tuple[str, str, int], ...]


@dataclass(frozen=True)
class DimensionFuente:
    numero: int
    nombre: str
    subdimensiones: tuple[SubdimensionFuente, ...]


DIMENSIONES: tuple[DimensionFuente, ...] = (
    DimensionFuente(
        numero=1,
        nombre="Liderazgo",
        subdimensiones=(
            SubdimensionFuente(
                numero=1,
                nombre="Liderazgo del sostenedor",
                estandares=(
                    (
                        "1.1",
                        "El sostenedor se responsabiliza por el desarrollo del Proyecto "
                        "Educativo Institucional, el desempeño y el cumplimiento de la "
                        "normativa vigente de los establecimientos a su cargo.",
                        33,
                    ),
                    (
                        "1.2",
                        "El sostenedor define formalmente las funciones que asumirá "
                        "centralizadamente y aquellas que delegará a los equipos directivos "
                        "de los establecimientos a su cargo, y cumple con sus compromisos.",
                        33,
                    ),
                    (
                        "1.3",
                        "El sostenedor comunica altas expectativas a los directores de los "
                        "establecimientos a su cargo, les establece metas desafiantes, "
                        "clarifica sus atribuciones y evalúa su desempeño.",
                        33,
                    ),
                    (
                        "1.4",
                        "El sostenedor introduce, de manera oportuna, los cambios "
                        "estructurales necesarios para asegurar la viabilidad y buen "
                        "funcionamiento de los establecimientos a su cargo.",
                        33,
                    ),
                    (
                        "1.5",
                        "El sostenedor genera canales fluidos de comunicación con los "
                        "directores y las comunidades educativas de los establecimientos a "
                        "su cargo, y con las instituciones del Estado pertinentes.",
                        33,
                    ),
                    (
                        "1.6",
                        "El sostenedor se asegura de que los establecimientos a su cargo "
                        "funcionen en red, y en el caso de tener solo un centro educativo "
                        "bajo su responsabilidad, procura establecer alianzas con "
                        "establecimientos similares.",
                        33,
                    ),
                ),
            ),
            SubdimensionFuente(
                numero=2,
                nombre="Liderazgo del director",
                estandares=(
                    (
                        "2.1",
                        "El director centra su gestión en el logro de los objetivos "
                        "académicos y formativos del establecimiento, y se responsabiliza "
                        "por sus resultados.",
                        41,
                    ),
                    (
                        "2.2",
                        "El director conduce de manera efectiva el funcionamiento general "
                        "del establecimiento.",
                        41,
                    ),
                    (
                        "2.3",
                        "El director instaura una cultura de altas expectativas y moviliza "
                        "a la comunidad educativa hacia la mejora continua.",
                        41,
                    ),
                    (
                        "2.4",
                        "El director instaura en el personal una cultura de compromiso y "
                        "colaboración con la tarea educativa.",
                        41,
                    ),
                    (
                        "2.5",
                        "El director instaura un ambiente cultural y académicamente "
                        "estimulante.",
                        41,
                    ),
                ),
            ),
            SubdimensionFuente(
                numero=3,
                nombre="Planificación y gestión de resultados",
                estandares=(
                    (
                        "3.1",
                        "El director elabora un plan de mejoramiento de acuerdo con el "
                        "Proyecto Educativo Institucional.",
                        47,
                    ),
                    (
                        "3.2",
                        "El director monitorea la implementación del plan de mejoramiento, "
                        "evalúa el cumplimiento de las metas y realiza adecuaciones cuando "
                        "corresponde.",
                        47,
                    ),
                    (
                        "3.3",
                        "El director y el equipo directivo sistematizan continuamente los "
                        "datos relevantes de la gestión escolar y los utilizan para tomar "
                        "decisiones.",
                        47,
                    ),
                ),
            ),
        ),
    ),
    DimensionFuente(
        numero=2,
        nombre="Gestión pedagógica",
        subdimensiones=(
            SubdimensionFuente(
                numero=4,
                nombre="Gestión curricular",
                estandares=(
                    (
                        "4.1",
                        "El director y el equipo técnico-pedagógico coordinan la "
                        "implementación efectiva de las Bases Curriculares y los programas "
                        "de estudio.",
                        55,
                    ),
                    (
                        "4.2",
                        "El director y el equipo técnico-pedagógico acuerdan con los "
                        "docentes lineamientos pedagógicos comunes para la implementación "
                        "efectiva del currículum.",
                        55,
                    ),
                    (
                        "4.3",
                        "El equipo directivo gestiona la elaboración de planificaciones que "
                        "contribuyen a la conducción efectiva de los procesos de "
                        "enseñanza-aprendizaje.",
                        55,
                    ),
                    (
                        "4.4",
                        "El equipo directivo y el técnico-pedagógico acompañan a los "
                        "docentes mediante la observación y retroalimentación de clases.",
                        55,
                    ),
                    (
                        "4.5",
                        "El director y el equipo técnico-pedagógico coordinan un proceso "
                        "efectivo de evaluación y monitoreo de los aprendizajes para la toma "
                        "de decisiones pedagógicas.",
                        55,
                    ),
                ),
            ),
            SubdimensionFuente(
                numero=5,
                nombre="Enseñanza y aprendizaje en el aula",
                estandares=(
                    (
                        "5.1",
                        "Los docentes centran sus clases en los Objetivos de Aprendizaje "
                        "estipulados en las Bases Curriculares, con un manejo riguroso de "
                        "las habilidades, contenidos y actitudes a desarrollar.",
                        61,
                    ),
                    (
                        "5.2",
                        "Los docentes usan estrategias efectivas de enseñanza-aprendizaje "
                        "para el logro de los Objetivos de Aprendizaje.",
                        61,
                    ),
                    (
                        "5.3",
                        "Los docentes establecen vínculos pedagógicos positivos con todos "
                        "sus estudiantes y generan motivación por la asignatura.",
                        61,
                    ),
                    (
                        "5.4",
                        "Los docentes monitorean el aprendizaje de sus estudiantes y les "
                        "entregan retroalimentación constante durante las clases.",
                        61,
                    ),
                    (
                        "5.5",
                        "Los docentes se aseguran de que todos sus estudiantes trabajen en "
                        "clases y promueven el estudio independiente y la responsabilidad.",
                        61,
                    ),
                    (
                        "5.6",
                        "Los docentes hacen uso efectivo del tiempo de clases para que este "
                        "se destine al proceso de enseñanza-aprendizaje.",
                        61,
                    ),
                ),
            ),
            SubdimensionFuente(
                numero=6,
                nombre="Apoyo al desarrollo de los estudiantes",
                estandares=(
                    (
                        "6.1",
                        "El equipo técnico-pedagógico y los docentes identifican "
                        "tempranamente a los estudiantes que presentan vacíos de aprendizaje "
                        "o necesidades educativas especiales, y articulan los apoyos "
                        "necesarios.",
                        69,
                    ),
                    (
                        "6.2",
                        "El equipo directivo, en conjunto con los docentes, implementan "
                        "estrategias efectivas para potenciar a los estudiantes con "
                        "intereses diversos y habilidades destacadas.",
                        69,
                    ),
                    (
                        "6.3",
                        "El equipo directivo y los docentes identifican a tiempo a los "
                        "estudiantes que presentan dificultades sociales, afectivas y "
                        "conductuales, e implementan medidas efectivas para apoyarlos.",
                        69,
                    ),
                    (
                        "6.4",
                        "El equipo directivo y los docentes implementan estrategias "
                        "efectivas para evitar la deserción escolar.",
                        69,
                    ),
                    (
                        "6.5",
                        "El equipo directivo y el técnico-pedagógico incorporan un enfoque "
                        "inclusivo e intercultural para asegurar el desarrollo de los "
                        "estudiantes de distintas culturas.",
                        69,
                    ),
                ),
            ),
        ),
    ),
    DimensionFuente(
        numero=3,
        nombre="Formación y convivencia",
        subdimensiones=(
            SubdimensionFuente(
                numero=7,
                nombre="Formación",
                estandares=(
                    (
                        "7.1",
                        "El equipo directivo planifica, implementa y monitorea programas e "
                        "iniciativas para la formación integral de sus estudiantes de acuerdo "
                        "con el Proyecto Educativo Institucional.",
                        79,
                    ),
                    (
                        "7.2",
                        "El profesor jefe acompaña activamente a los estudiantes de su "
                        "curso y los orienta formativa y académicamente.",
                        79,
                    ),
                    (
                        "7.3",
                        "El equipo directivo y los docentes transmiten altas expectativas a "
                        "los estudiantes, y los orientan y apoyan en la toma de decisiones "
                        "sobre su futuro.",
                        79,
                    ),
                    (
                        "7.4",
                        "El equipo directivo y los docentes promueven hábitos de vida "
                        "saludable y conductas de autocuidado entre los estudiantes.",
                        79,
                    ),
                    (
                        "7.5",
                        "El equipo directivo y los profesores jefe promueven de manera "
                        "activa que las familias y los apoderados se involucren y participen "
                        "en el proceso educativo de los estudiantes.",
                        79,
                    ),
                ),
            ),
            SubdimensionFuente(
                numero=8,
                nombre="Convivencia",
                estandares=(
                    (
                        "8.1",
                        "El equipo directivo y los docentes promueven, modelan y aseguran un "
                        "ambiente de amabilidad y respeto entre todos los miembros de la "
                        "comunidad educativa.",
                        85,
                    ),
                    (
                        "8.2",
                        "El equipo directivo y los docentes valoran y promueven la "
                        "diversidad, incluyendo la equidad de género, como parte de la "
                        "riqueza de los grupos humanos, y previenen cualquier tipo de "
                        "discriminación.",
                        85,
                    ),
                    (
                        "8.3",
                        "El equipo directivo difunde y exige el cumplimiento del Reglamento "
                        "de Convivencia, que explicita las normas para organizar la vida en "
                        "común.",
                        85,
                    ),
                    (
                        "8.4",
                        "El equipo directivo y los docentes acuerdan reglas y procedimientos "
                        "para facilitar el desarrollo de las actividades pedagógicas.",
                        85,
                    ),
                    (
                        "8.5",
                        "El personal del establecimiento resguarda la integridad física y "
                        "psicológica de todos los estudiantes durante la jornada escolar.",
                        85,
                    ),
                    (
                        "8.6",
                        "El equipo directivo y los docentes abordan decididamente las "
                        "conductas que atentan contra la sana convivencia dentro del "
                        "establecimiento.",
                        85,
                    ),
                ),
            ),
            SubdimensionFuente(
                numero=9,
                nombre="Participación y vida democrática",
                estandares=(
                    (
                        "9.1",
                        "El equipo directivo y los docentes promueven el sentido de "
                        "pertenencia y participación en torno al Proyecto Educativo "
                        "Institucional.",
                        93,
                    ),
                    (
                        "9.2",
                        "El personal del establecimiento promueve entre los estudiantes un "
                        "sentido de responsabilidad con la sociedad y el medio ambiente, y "
                        "los motivan a realizar aportes concretos.",
                        93,
                    ),
                    (
                        "9.3",
                        "El equipo directivo y los docentes fomentan entre los estudiantes "
                        "la expresión de opiniones, la deliberación y el debate fundamentado "
                        "de ideas.",
                        93,
                    ),
                    (
                        "9.4",
                        "El equipo directivo promueve la formación democrática y ciudadana, "
                        "y la participación activa de los estudiantes mediante el apoyo al "
                        "Centro de Alumnos y a las directivas de curso.",
                        93,
                    ),
                    (
                        "9.5",
                        "El equipo directivo promueve la participación activa de los "
                        "distintos estamentos de la comunidad educativa para apoyar el "
                        "desarrollo del Proyecto Educativo Institucional.",
                        93,
                    ),
                ),
            ),
        ),
    ),
    DimensionFuente(
        numero=4,
        nombre="Gestión de recursos",
        subdimensiones=(
            SubdimensionFuente(
                numero=10,
                nombre="Gestión de personal",
                estandares=(
                    (
                        "10.1",
                        "El sostenedor o el equipo directivo organiza y maneja de manera "
                        "efectiva los aspectos administrativos del personal.",
                        103,
                    ),
                    (
                        "10.2",
                        "El sostenedor o el equipo directivo implementa estrategias "
                        "efectivas para contar con personal idóneo y competente.",
                        103,
                    ),
                    (
                        "10.3",
                        "El equipo directivo implementa un sistema de evaluación y "
                        "retroalimentación del desempeño del personal.",
                        103,
                    ),
                    (
                        "10.4",
                        "El sostenedor o el equipo directivo gestiona el desarrollo "
                        "profesional y técnico del personal según las necesidades pedagógicas "
                        "y administrativas del establecimiento.",
                        103,
                    ),
                    (
                        "10.5",
                        "El sostenedor y el equipo directivo promueven un clima laboral "
                        "positivo.",
                        103,
                    ),
                ),
            ),
            SubdimensionFuente(
                numero=11,
                nombre="Gestión de recursos financieros",
                estandares=(
                    (
                        "11.1",
                        "El sostenedor o el equipo directivo gestiona la matrícula y la "
                        "asistencia de los estudiantes.",
                        109,
                    ),
                    (
                        "11.2",
                        "El sostenedor asegura la sustentabilidad del Proyecto Educativo "
                        "Institucional de los establecimientos a su cargo, rigiéndose por un "
                        "presupuesto, controlando los gastos y rindiendo cuenta del uso de "
                        "los recursos.",
                        109,
                    ),
                    (
                        "11.3",
                        "El sostenedor y el equipo directivo se aseguran de cumplir con la "
                        "normativa vigente.",
                        109,
                    ),
                    (
                        "11.4",
                        "El sostenedor y el equipo directivo conocen las redes, programas de "
                        "apoyo y asistencia técnica disponibles, y los usan para potenciar su "
                        "Proyecto Educativo Institucional.",
                        109,
                    ),
                ),
            ),
            SubdimensionFuente(
                numero=12,
                nombre="Gestión de recursos educativos",
                estandares=(
                    (
                        "12.1",
                        "El sostenedor y el equipo directivo se aseguran de mantener la "
                        "infraestructura y el equipamiento en buen estado para desarrollar la "
                        "labor educativa.",
                        115,
                    ),
                    (
                        "12.2",
                        "El sostenedor y el equipo directivo se aseguran de contar con los "
                        "recursos didácticos y promueven su uso para potenciar el aprendizaje "
                        "de los estudiantes.",
                        115,
                    ),
                    (
                        "12.3",
                        "El sostenedor y el equipo directivo se aseguran de contar con una "
                        "biblioteca escolar CRA para apoyar el aprendizaje de los estudiantes "
                        "y fomentar el hábito lector.",
                        115,
                    ),
                ),
            ),
        ),
    ),
)

# Cantidad oficial de estándares por subdimensión (control de integridad).
CONTEOS_POR_SUBDIMENSION: dict[int, int] = {
    1: 6,
    2: 5,
    3: 3,
    4: 5,
    5: 6,
    6: 5,
    7: 5,
    8: 6,
    9: 5,
    10: 5,
    11: 4,
    12: 3,
}


def validar_catalogo() -> None:
    """Falla si la copia canónica no cumple la estructura oficial."""
    if len(DIMENSIONES) != TOTAL_DIMENSIONES:
        raise ValueError("El catálogo debe tener 4 dimensiones.")
    subdimensiones = [s for d in DIMENSIONES for s in d.subdimensiones]
    if len(subdimensiones) != TOTAL_SUBDIMENSIONES:
        raise ValueError("El catálogo debe tener 12 subdimensiones.")
    codigos: set[str] = set()
    total = 0
    for dimension in DIMENSIONES:
        for subdimension in dimension.subdimensiones:
            cantidad = len(subdimension.estandares)
            if cantidad != CONTEOS_POR_SUBDIMENSION[subdimension.numero]:
                raise ValueError(
                    f"La subdimensión {subdimension.numero} tiene {cantidad} estándares."
                )
            for codigo, enunciado, pagina in subdimension.estandares:
                if codigo in codigos:
                    raise ValueError(f"Código duplicado: {codigo}")
                if not codigo.startswith(f"{subdimension.numero}."):
                    raise ValueError(f"El código {codigo} no corresponde a su subdimensión.")
                if not enunciado.endswith("."):
                    raise ValueError(f"El enunciado {codigo} no termina en punto.")
                if pagina < 1:
                    raise ValueError(f"El estándar {codigo} no tiene página de origen.")
                codigos.add(codigo)
                total += 1
    if total != TOTAL_ESTANDARES:
        raise ValueError(f"El catálogo tiene {total} estándares en vez de 58.")
