# ruff: noqa: E501
from sqlalchemy.orm import Session

from app.models.pme import CatalogoEstandar

# 58 Estándares Indicativos de Desempeño (Decreto Supremo de Educación N° 27/2020, MINEDUC).
# Formato: (codigo, dimension, subdimension, descripcion, pagina_pdf).
ESTANDARES: list[tuple[str, str, str, str, int]] = [
    (
        "1.1",
        "Liderazgo",
        "Liderazgo del sostenedor",
        "El sostenedor se responsabiliza por el desarrollo del Proyecto Educativo Institucional, el desempeño y el cumplimiento de la normativa vigente de los establecimientos a su cargo.",
        33,
    ),
    (
        "1.2",
        "Liderazgo",
        "Liderazgo del sostenedor",
        "El sostenedor define formalmente las funciones que asumirá centralizadamente y aquellas que delegará a los equipos directivos de los establecimientos a su cargo, y cumple con sus compromisos.",
        33,
    ),
    (
        "1.3",
        "Liderazgo",
        "Liderazgo del sostenedor",
        "El sostenedor comunica altas expectativas a los directores de los establecimientos a su cargo, les establece metas desafiantes, clarifica sus atribuciones y evalúa su desempeño.",
        33,
    ),
    (
        "1.4",
        "Liderazgo",
        "Liderazgo del sostenedor",
        "El sostenedor introduce, de manera oportuna, los cambios estructurales necesarios para asegurar la viabilidad y buen funcionamiento de los establecimientos a su cargo.",
        33,
    ),
    (
        "1.5",
        "Liderazgo",
        "Liderazgo del sostenedor",
        "El sostenedor genera canales fluidos de comunicación con los directores y las comunidades educativas de los establecimientos a su cargo, y con las instituciones del Estado pertinentes.",
        33,
    ),
    (
        "1.6",
        "Liderazgo",
        "Liderazgo del sostenedor",
        "El sostenedor se asegura de que los establecimientos a su cargo funcionen en red, y en el caso de tener solo un centro educativo bajo su responsabilidad, procura establecer alianzas con establecimientos similares.",
        33,
    ),
    (
        "2.1",
        "Liderazgo",
        "Liderazgo del director",
        "El director centra su gestión en el logro de los objetivos académicos y formativos del establecimiento, y se responsabiliza por sus resultados.",
        41,
    ),
    (
        "2.2",
        "Liderazgo",
        "Liderazgo del director",
        "El director conduce de manera efectiva el funcionamiento general del establecimiento.",
        41,
    ),
    (
        "2.3",
        "Liderazgo",
        "Liderazgo del director",
        "El director instaura una cultura de altas expectativas y moviliza a la comunidad educativa hacia la mejora continua.",
        41,
    ),
    (
        "2.4",
        "Liderazgo",
        "Liderazgo del director",
        "El director instaura en el personal una cultura de compromiso y colaboración con la tarea educativa.",
        41,
    ),
    (
        "2.5",
        "Liderazgo",
        "Liderazgo del director",
        "El director instaura un ambiente cultural y académicamente estimulante.",
        41,
    ),
    (
        "3.1",
        "Liderazgo",
        "Planificación y gestión de resultados",
        "El director elabora un plan de mejoramiento de acuerdo con el Proyecto Educativo Institucional.",
        47,
    ),
    (
        "3.2",
        "Liderazgo",
        "Planificación y gestión de resultados",
        "El director monitorea la implementación del plan de mejoramiento, evalúa el cumplimiento de las metas y realiza adecuaciones cuando corresponde.",
        47,
    ),
    (
        "3.3",
        "Liderazgo",
        "Planificación y gestión de resultados",
        "El director y el equipo directivo sistematizan continuamente los datos relevantes de la gestión escolar y los utilizan para tomar decisiones.",
        47,
    ),
    (
        "4.1",
        "Gestión pedagógica",
        "Gestión curricular",
        "El director y el equipo técnico-pedagógico coordinan la implementación efectiva de las Bases Curriculares y los programas de estudio.",
        55,
    ),
    (
        "4.2",
        "Gestión pedagógica",
        "Gestión curricular",
        "El director y el equipo técnico-pedagógico acuerdan con los docentes lineamientos pedagógicos comunes para la implementación efectiva del currículum.",
        55,
    ),
    (
        "4.3",
        "Gestión pedagógica",
        "Gestión curricular",
        "El equipo directivo gestiona la elaboración de planificaciones que contribuyen a la conducción efectiva de los procesos de enseñanza-aprendizaje.",
        55,
    ),
    (
        "4.4",
        "Gestión pedagógica",
        "Gestión curricular",
        "El equipo directivo y el técnico-pedagógico acompañan a los docentes mediante la observación y retroalimentación de clases.",
        55,
    ),
    (
        "4.5",
        "Gestión pedagógica",
        "Gestión curricular",
        "El director y el equipo técnico-pedagógico coordinan un proceso efectivo de evaluación y monitoreo de los aprendizajes para la toma de decisiones pedagógicas.",
        55,
    ),
    (
        "5.1",
        "Gestión pedagógica",
        "Enseñanza y aprendizaje en el aula",
        "Los docentes centran sus clases en los Objetivos de Aprendizaje estipulados en las Bases Curriculares, con un manejo riguroso de las habilidades, contenidos y actitudes a desarrollar.",
        61,
    ),
    (
        "5.2",
        "Gestión pedagógica",
        "Enseñanza y aprendizaje en el aula",
        "Los docentes usan estrategias efectivas de enseñanza-aprendizaje para el logro de los Objetivos de Aprendizaje.",
        61,
    ),
    (
        "5.3",
        "Gestión pedagógica",
        "Enseñanza y aprendizaje en el aula",
        "Los docentes establecen vínculos pedagógicos positivos con todos sus estudiantes y generan motivación por la asignatura.",
        61,
    ),
    (
        "5.4",
        "Gestión pedagógica",
        "Enseñanza y aprendizaje en el aula",
        "Los docentes monitorean el aprendizaje de sus estudiantes y les entregan retroalimentación constante durante las clases.",
        61,
    ),
    (
        "5.5",
        "Gestión pedagógica",
        "Enseñanza y aprendizaje en el aula",
        "Los docentes se aseguran de que todos sus estudiantes trabajen en clases y promueven el estudio independiente y la responsabilidad.",
        61,
    ),
    (
        "5.6",
        "Gestión pedagógica",
        "Enseñanza y aprendizaje en el aula",
        "Los docentes hacen uso efectivo del tiempo de clases para que este se destine al proceso de enseñanza-aprendizaje.",
        61,
    ),
    (
        "6.1",
        "Gestión pedagógica",
        "Apoyo al desarrollo de los estudiantes",
        "El equipo técnico-pedagógico y los docentes identifican tempranamente a los estudiantes que presentan vacíos de aprendizaje o necesidades educativas especiales, y articulan los apoyos necesarios.",
        69,
    ),
    (
        "6.2",
        "Gestión pedagógica",
        "Apoyo al desarrollo de los estudiantes",
        "El equipo directivo, en conjunto con los docentes, implementan estrategias efectivas para potenciar a los estudiantes con intereses diversos y habilidades destacadas.",
        69,
    ),
    (
        "6.3",
        "Gestión pedagógica",
        "Apoyo al desarrollo de los estudiantes",
        "El equipo directivo y los docentes identifican a tiempo a los estudiantes que presentan dificultades sociales, afectivas y conductuales, e implementan medidas efectivas para apoyarlos.",
        69,
    ),
    (
        "6.4",
        "Gestión pedagógica",
        "Apoyo al desarrollo de los estudiantes",
        "El equipo directivo y los docentes implementan estrategias efectivas para evitar la deserción escolar.",
        69,
    ),
    (
        "6.5",
        "Gestión pedagógica",
        "Apoyo al desarrollo de los estudiantes",
        "El equipo directivo y el técnico-pedagógico incorporan un enfoque inclusivo e intercultural para asegurar el desarrollo de los estudiantes de distintas culturas.",
        69,
    ),
    (
        "7.1",
        "Formación y convivencia",
        "Formación",
        "El equipo directivo planifica, implementa y monitorea programas e iniciativas para la formación integral de sus estudiantes de acuerdo con el Proyecto Educativo Institucional.",
        79,
    ),
    (
        "7.2",
        "Formación y convivencia",
        "Formación",
        "El profesor jefe acompaña activamente a los estudiantes de su curso y los orienta formativa y académicamente.",
        79,
    ),
    (
        "7.3",
        "Formación y convivencia",
        "Formación",
        "El equipo directivo y los docentes transmiten altas expectativas a los estudiantes, y los orientan y apoyan en la toma de decisiones sobre su futuro.",
        79,
    ),
    (
        "7.4",
        "Formación y convivencia",
        "Formación",
        "El equipo directivo y los docentes promueven hábitos de vida saludable y conductas de autocuidado entre los estudiantes.",
        79,
    ),
    (
        "7.5",
        "Formación y convivencia",
        "Formación",
        "El equipo directivo y los profesores jefe promueven de manera activa que las familias y los apoderados se involucren y participen en el proceso educativo de los estudiantes.",
        79,
    ),
    (
        "8.1",
        "Formación y convivencia",
        "Convivencia",
        "El equipo directivo y los docentes promueven, modelan y aseguran un ambiente de amabilidad y respeto entre todos los miembros de la comunidad educativa.",
        85,
    ),
    (
        "8.2",
        "Formación y convivencia",
        "Convivencia",
        "El equipo directivo y los docentes valoran y promueven la diversidad, incluyendo la equidad de género, como parte de la riqueza de los grupos humanos, y previenen cualquier tipo de discriminación.",
        85,
    ),
    (
        "8.3",
        "Formación y convivencia",
        "Convivencia",
        "El equipo directivo difunde y exige el cumplimiento del Reglamento de Convivencia, que explicita las normas para organizar la vida en común.",
        85,
    ),
    (
        "8.4",
        "Formación y convivencia",
        "Convivencia",
        "El equipo directivo y los docentes acuerdan reglas y procedimientos para facilitar el desarrollo de las actividades pedagógicas.",
        85,
    ),
    (
        "8.5",
        "Formación y convivencia",
        "Convivencia",
        "El personal del establecimiento resguarda la integridad física y psicológica de todos los estudiantes durante la jornada escolar.",
        85,
    ),
    (
        "8.6",
        "Formación y convivencia",
        "Convivencia",
        "El equipo directivo y los docentes abordan decididamente las conductas que atentan contra la sana convivencia dentro del establecimiento.",
        85,
    ),
    (
        "9.1",
        "Formación y convivencia",
        "Participación y vida democrática",
        "El equipo directivo y los docentes promueven el sentido de pertenencia y participación en torno al Proyecto Educativo Institucional.",
        93,
    ),
    (
        "9.2",
        "Formación y convivencia",
        "Participación y vida democrática",
        "El personal del establecimiento promueve entre los estudiantes un sentido de responsabilidad con la sociedad y el medio ambiente, y los motivan a realizar aportes concretos.",
        93,
    ),
    (
        "9.3",
        "Formación y convivencia",
        "Participación y vida democrática",
        "El equipo directivo y los docentes fomentan entre los estudiantes la expresión de opiniones, la deliberación y el debate fundamentado de ideas.",
        93,
    ),
    (
        "9.4",
        "Formación y convivencia",
        "Participación y vida democrática",
        "El equipo directivo promueve la formación democrática y ciudadana, y la participación activa de los estudiantes mediante el apoyo al Centro de Alumnos y a las directivas de curso.",
        93,
    ),
    (
        "9.5",
        "Formación y convivencia",
        "Participación y vida democrática",
        "El equipo directivo promueve la participación activa de los distintos estamentos de la comunidad educativa para apoyar el desarrollo del Proyecto Educativo Institucional.",
        93,
    ),
    (
        "10.1",
        "Gestión de recursos",
        "Gestión de personal",
        "El sostenedor o el equipo directivo organiza y maneja de manera efectiva los aspectos administrativos del personal.",
        103,
    ),
    (
        "10.2",
        "Gestión de recursos",
        "Gestión de personal",
        "El sostenedor o el equipo directivo implementa estrategias efectivas para contar con personal idóneo y competente.",
        103,
    ),
    (
        "10.3",
        "Gestión de recursos",
        "Gestión de personal",
        "El equipo directivo implementa un sistema de evaluación y retroalimentación del desempeño del personal.",
        103,
    ),
    (
        "10.4",
        "Gestión de recursos",
        "Gestión de personal",
        "El sostenedor o el equipo directivo gestiona el desarrollo profesional y técnico del personal según las necesidades pedagógicas y administrativas del establecimiento.",
        103,
    ),
    (
        "10.5",
        "Gestión de recursos",
        "Gestión de personal",
        "El sostenedor y el equipo directivo promueven un clima laboral positivo.",
        103,
    ),
    (
        "11.1",
        "Gestión de recursos",
        "Gestión de recursos financieros",
        "El sostenedor o el equipo directivo gestiona la matrícula y la asistencia de los estudiantes.",
        109,
    ),
    (
        "11.2",
        "Gestión de recursos",
        "Gestión de recursos financieros",
        "El sostenedor asegura la sustentabilidad del Proyecto Educativo Institucional de los establecimientos a su cargo, rigiéndose por un presupuesto, controlando los gastos y rindiendo cuenta del uso de los recursos.",
        109,
    ),
    (
        "11.3",
        "Gestión de recursos",
        "Gestión de recursos financieros",
        "El sostenedor y el equipo directivo se aseguran de cumplir con la normativa vigente.",
        109,
    ),
    (
        "11.4",
        "Gestión de recursos",
        "Gestión de recursos financieros",
        "El sostenedor y el equipo directivo conocen las redes, programas de apoyo y asistencia técnica disponibles, y los usan para potenciar su Proyecto Educativo Institucional.",
        109,
    ),
    (
        "12.1",
        "Gestión de recursos",
        "Gestión de recursos educativos",
        "El sostenedor y el equipo directivo se aseguran de mantener la infraestructura y el equipamiento en buen estado para desarrollar la labor educativa.",
        115,
    ),
    (
        "12.2",
        "Gestión de recursos",
        "Gestión de recursos educativos",
        "El sostenedor y el equipo directivo se aseguran de contar con los recursos didácticos y promueven su uso para potenciar el aprendizaje de los estudiantes.",
        115,
    ),
    (
        "12.3",
        "Gestión de recursos",
        "Gestión de recursos educativos",
        "El sostenedor y el equipo directivo se aseguran de contar con una biblioteca escolar CRA para apoyar el aprendizaje de los estudiantes y fomentar el hábito lector.",
        115,
    ),
]


def seed_estandares(db: Session) -> int:
    creados = 0
    for codigo, dimension, subdimension, descripcion, pagina in ESTANDARES:
        existente = db.query(CatalogoEstandar).filter(CatalogoEstandar.codigo == codigo).first()
        if existente is None:
            db.add(
                CatalogoEstandar(
                    codigo=codigo,
                    dimension=dimension,
                    subdimension=subdimension,
                    descripcion=descripcion,
                    pagina_pdf=pagina,
                )
            )
            creados += 1
        else:
            existente.dimension = dimension
            existente.subdimension = subdimension
            existente.descripcion = descripcion
            existente.pagina_pdf = pagina
    db.commit()
    return creados


if __name__ == "__main__":
    from app.core.database import SessionLocal

    db = SessionLocal()
    try:
        print(f"Estándares sembrados: {len(ESTANDARES)} ({seed_estandares(db)} nuevos)")
    finally:
        db.close()
