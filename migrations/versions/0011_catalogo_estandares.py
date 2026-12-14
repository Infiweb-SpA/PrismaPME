"""catalogo de estandares indicativos

Revision ID: 0011_catalogo_estandares
Revises: 0010_apoderados
Create Date: 2026-12-14

Carga el catálogo oficial de Estándares Indicativos de Desempeño desde
``docs/articles-207508_estandar.pdf`` (Decreto Supremo de Educación N° 27/2020):
58 estándares en 4 dimensiones y 12 subdimensiones, cada uno con la página del
PDF donde aparece su enunciado.

La migración lleva su propia copia literal de los datos (es una instantánea).
La copia canónica vive en ``domain/pme/catalogo.py`` y una prueba verifica que
coincidan.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from prismapme.infrastructure.db.types import nuevo_id

revision: str = "0011_catalogo_estandares"
down_revision: str | None = "0010_apoderados"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

FUENTE_DOCUMENTO = (
    "Decreto Supremo de Educación N° 27/2020 — Estándares Indicativos de "
    "Desempeño para los Establecimientos Educacionales y sus Sostenedores "
    "(MINEDUC, 2021)"
)
FUENTE_ARCHIVO = 'docs/articles-207508_estandar.pdf'

DIMENSIONES: list[tuple[int, str]] = [(1, 'Liderazgo'),
 (2, 'Gestión pedagógica'),
 (3, 'Formación y convivencia'),
 (4, 'Gestión de recursos')]

SUBDIMENSIONES: list[tuple[int, str, int]] = [(1, 'Liderazgo del sostenedor', 1),
 (2, 'Liderazgo del director', 1),
 (3, 'Planificación y gestión de resultados', 1),
 (4, 'Gestión curricular', 2),
 (5, 'Enseñanza y aprendizaje en el aula', 2),
 (6, 'Apoyo al desarrollo de los estudiantes', 2),
 (7, 'Formación', 3),
 (8, 'Convivencia', 3),
 (9, 'Participación y vida democrática', 3),
 (10, 'Gestión de personal', 4),
 (11, 'Gestión de recursos financieros', 4),
 (12, 'Gestión de recursos educativos', 4)]

# (codigo, numero de subdimension, enunciado, pagina fisica del PDF)
ESTANDARES: list[tuple[str, int, str, int]] = [('1.1',
  1,
  'El sostenedor se responsabiliza por el desarrollo del Proyecto Educativo '
  'Institucional, el desempeño y el cumplimiento de la normativa vigente de los '
  'establecimientos a su cargo.',
  33),
 ('1.2',
  1,
  'El sostenedor define formalmente las funciones que asumirá centralizadamente y '
  'aquellas que delegará a los equipos directivos de los establecimientos a su cargo, '
  'y cumple con sus compromisos.',
  33),
 ('1.3',
  1,
  'El sostenedor comunica altas expectativas a los directores de los establecimientos '
  'a su cargo, les establece metas desafiantes, clarifica sus atribuciones y evalúa su '
  'desempeño.',
  33),
 ('1.4',
  1,
  'El sostenedor introduce, de manera oportuna, los cambios estructurales necesarios '
  'para asegurar la viabilidad y buen funcionamiento de los establecimientos a su '
  'cargo.',
  33),
 ('1.5',
  1,
  'El sostenedor genera canales fluidos de comunicación con los directores y las '
  'comunidades educativas de los establecimientos a su cargo, y con las instituciones '
  'del Estado pertinentes.',
  33),
 ('1.6',
  1,
  'El sostenedor se asegura de que los establecimientos a su cargo funcionen en red, y '
  'en el caso de tener solo un centro educativo bajo su responsabilidad, procura '
  'establecer alianzas con establecimientos similares.',
  33),
 ('2.1',
  2,
  'El director centra su gestión en el logro de los objetivos académicos y formativos '
  'del establecimiento, y se responsabiliza por sus resultados.',
  41),
 ('2.2',
  2,
  'El director conduce de manera efectiva el funcionamiento general del '
  'establecimiento.',
  41),
 ('2.3',
  2,
  'El director instaura una cultura de altas expectativas y moviliza a la comunidad '
  'educativa hacia la mejora continua.',
  41),
 ('2.4',
  2,
  'El director instaura en el personal una cultura de compromiso y colaboración con la '
  'tarea educativa.',
  41),
 ('2.5',
  2,
  'El director instaura un ambiente cultural y académicamente estimulante.',
  41),
 ('3.1',
  3,
  'El director elabora un plan de mejoramiento de acuerdo con el Proyecto Educativo '
  'Institucional.',
  47),
 ('3.2',
  3,
  'El director monitorea la implementación del plan de mejoramiento, evalúa el '
  'cumplimiento de las metas y realiza adecuaciones cuando corresponde.',
  47),
 ('3.3',
  3,
  'El director y el equipo directivo sistematizan continuamente los datos relevantes '
  'de la gestión escolar y los utilizan para tomar decisiones.',
  47),
 ('4.1',
  4,
  'El director y el equipo técnico-pedagógico coordinan la implementación efectiva de '
  'las Bases Curriculares y los programas de estudio.',
  55),
 ('4.2',
  4,
  'El director y el equipo técnico-pedagógico acuerdan con los docentes lineamientos '
  'pedagógicos comunes para la implementación efectiva del currículum.',
  55),
 ('4.3',
  4,
  'El equipo directivo gestiona la elaboración de planificaciones que contribuyen a la '
  'conducción efectiva de los procesos de enseñanza-aprendizaje.',
  55),
 ('4.4',
  4,
  'El equipo directivo y el técnico-pedagógico acompañan a los docentes mediante la '
  'observación y retroalimentación de clases.',
  55),
 ('4.5',
  4,
  'El director y el equipo técnico-pedagógico coordinan un proceso efectivo de '
  'evaluación y monitoreo de los aprendizajes para la toma de decisiones pedagógicas.',
  55),
 ('5.1',
  5,
  'Los docentes centran sus clases en los Objetivos de Aprendizaje estipulados en las '
  'Bases Curriculares, con un manejo riguroso de las habilidades, contenidos y '
  'actitudes a desarrollar.',
  61),
 ('5.2',
  5,
  'Los docentes usan estrategias efectivas de enseñanza-aprendizaje para el logro de '
  'los Objetivos de Aprendizaje.',
  61),
 ('5.3',
  5,
  'Los docentes establecen vínculos pedagógicos positivos con todos sus estudiantes y '
  'generan motivación por la asignatura.',
  61),
 ('5.4',
  5,
  'Los docentes monitorean el aprendizaje de sus estudiantes y les entregan '
  'retroalimentación constante durante las clases.',
  61),
 ('5.5',
  5,
  'Los docentes se aseguran de que todos sus estudiantes trabajen en clases y '
  'promueven el estudio independiente y la responsabilidad.',
  61),
 ('5.6',
  5,
  'Los docentes hacen uso efectivo del tiempo de clases para que este se destine al '
  'proceso de enseñanza-aprendizaje.',
  61),
 ('6.1',
  6,
  'El equipo técnico-pedagógico y los docentes identifican tempranamente a los '
  'estudiantes que presentan vacíos de aprendizaje o necesidades educativas '
  'especiales, y articulan los apoyos necesarios.',
  69),
 ('6.2',
  6,
  'El equipo directivo, en conjunto con los docentes, implementan estrategias '
  'efectivas para potenciar a los estudiantes con intereses diversos y habilidades '
  'destacadas.',
  69),
 ('6.3',
  6,
  'El equipo directivo y los docentes identifican a tiempo a los estudiantes que '
  'presentan dificultades sociales, afectivas y conductuales, e implementan medidas '
  'efectivas para apoyarlos.',
  69),
 ('6.4',
  6,
  'El equipo directivo y los docentes implementan estrategias efectivas para evitar la '
  'deserción escolar.',
  69),
 ('6.5',
  6,
  'El equipo directivo y el técnico-pedagógico incorporan un enfoque inclusivo e '
  'intercultural para asegurar el desarrollo de los estudiantes de distintas culturas.',
  69),
 ('7.1',
  7,
  'El equipo directivo planifica, implementa y monitorea programas e iniciativas para '
  'la formación integral de sus estudiantes de acuerdo con el Proyecto Educativo '
  'Institucional.',
  79),
 ('7.2',
  7,
  'El profesor jefe acompaña activamente a los estudiantes de su curso y los orienta '
  'formativa y académicamente.',
  79),
 ('7.3',
  7,
  'El equipo directivo y los docentes transmiten altas expectativas a los estudiantes, '
  'y los orientan y apoyan en la toma de decisiones sobre su futuro.',
  79),
 ('7.4',
  7,
  'El equipo directivo y los docentes promueven hábitos de vida saludable y conductas '
  'de autocuidado entre los estudiantes.',
  79),
 ('7.5',
  7,
  'El equipo directivo y los profesores jefe promueven de manera activa que las '
  'familias y los apoderados se involucren y participen en el proceso educativo de los '
  'estudiantes.',
  79),
 ('8.1',
  8,
  'El equipo directivo y los docentes promueven, modelan y aseguran un ambiente de '
  'amabilidad y respeto entre todos los miembros de la comunidad educativa.',
  85),
 ('8.2',
  8,
  'El equipo directivo y los docentes valoran y promueven la diversidad, incluyendo la '
  'equidad de género, como parte de la riqueza de los grupos humanos, y previenen '
  'cualquier tipo de discriminación.',
  85),
 ('8.3',
  8,
  'El equipo directivo difunde y exige el cumplimiento del Reglamento de Convivencia, '
  'que explicita las normas para organizar la vida en común.',
  85),
 ('8.4',
  8,
  'El equipo directivo y los docentes acuerdan reglas y procedimientos para facilitar '
  'el desarrollo de las actividades pedagógicas.',
  85),
 ('8.5',
  8,
  'El personal del establecimiento resguarda la integridad física y psicológica de '
  'todos los estudiantes durante la jornada escolar.',
  85),
 ('8.6',
  8,
  'El equipo directivo y los docentes abordan decididamente las conductas que atentan '
  'contra la sana convivencia dentro del establecimiento.',
  85),
 ('9.1',
  9,
  'El equipo directivo y los docentes promueven el sentido de pertenencia y '
  'participación en torno al Proyecto Educativo Institucional.',
  93),
 ('9.2',
  9,
  'El personal del establecimiento promueve entre los estudiantes un sentido de '
  'responsabilidad con la sociedad y el medio ambiente, y los motivan a realizar '
  'aportes concretos.',
  93),
 ('9.3',
  9,
  'El equipo directivo y los docentes fomentan entre los estudiantes la expresión de '
  'opiniones, la deliberación y el debate fundamentado de ideas.',
  93),
 ('9.4',
  9,
  'El equipo directivo promueve la formación democrática y ciudadana, y la '
  'participación activa de los estudiantes mediante el apoyo al Centro de Alumnos y a '
  'las directivas de curso.',
  93),
 ('9.5',
  9,
  'El equipo directivo promueve la participación activa de los distintos estamentos de '
  'la comunidad educativa para apoyar el desarrollo del Proyecto Educativo '
  'Institucional.',
  93),
 ('10.1',
  10,
  'El sostenedor o el equipo directivo organiza y maneja de manera efectiva los '
  'aspectos administrativos del personal.',
  103),
 ('10.2',
  10,
  'El sostenedor o el equipo directivo implementa estrategias efectivas para contar '
  'con personal idóneo y competente.',
  103),
 ('10.3',
  10,
  'El equipo directivo implementa un sistema de evaluación y retroalimentación del '
  'desempeño del personal.',
  103),
 ('10.4',
  10,
  'El sostenedor o el equipo directivo gestiona el desarrollo profesional y técnico '
  'del personal según las necesidades pedagógicas y administrativas del '
  'establecimiento.',
  103),
 ('10.5',
  10,
  'El sostenedor y el equipo directivo promueven un clima laboral positivo.',
  103),
 ('11.1',
  11,
  'El sostenedor o el equipo directivo gestiona la matrícula y la asistencia de los '
  'estudiantes.',
  109),
 ('11.2',
  11,
  'El sostenedor asegura la sustentabilidad del Proyecto Educativo Institucional de '
  'los establecimientos a su cargo, rigiéndose por un presupuesto, controlando los '
  'gastos y rindiendo cuenta del uso de los recursos.',
  109),
 ('11.3',
  11,
  'El sostenedor y el equipo directivo se aseguran de cumplir con la normativa '
  'vigente.',
  109),
 ('11.4',
  11,
  'El sostenedor y el equipo directivo conocen las redes, programas de apoyo y '
  'asistencia técnica disponibles, y los usan para potenciar su Proyecto Educativo '
  'Institucional.',
  109),
 ('12.1',
  12,
  'El sostenedor y el equipo directivo se aseguran de mantener la infraestructura y el '
  'equipamiento en buen estado para desarrollar la labor educativa.',
  115),
 ('12.2',
  12,
  'El sostenedor y el equipo directivo se aseguran de contar con los recursos '
  'didácticos y promueven su uso para potenciar el aprendizaje de los estudiantes.',
  115),
 ('12.3',
  12,
  'El sostenedor y el equipo directivo se aseguran de contar con una biblioteca '
  'escolar CRA para apoyar el aprendizaje de los estudiantes y fomentar el hábito '
  'lector.',
  115)]


def upgrade() -> None:
    op.create_table(
        "dimension_estandar",
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(length=80), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dimension_estandar")),
        sa.UniqueConstraint("numero", name=op.f("uq_dimension_estandar_numero")),
    )

    op.create_table(
        "subdimension_estandar",
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("dimension_id", sa.String(length=36), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(
            ["dimension_id"],
            ["dimension_estandar.id"],
            name=op.f("fk_subdimension_estandar_dimension_id_dimension_estandar"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_subdimension_estandar")),
        sa.UniqueConstraint("numero", name=op.f("uq_subdimension_estandar_numero")),
    )
    op.create_index(
        op.f("ix_subdimension_estandar_dimension_id"),
        "subdimension_estandar",
        ["dimension_id"],
        unique=False,
    )

    op.create_table(
        "estandar_indicativo",
        sa.Column("codigo", sa.String(length=8), nullable=False),
        sa.Column("subdimension_id", sa.String(length=36), nullable=False),
        sa.Column("enunciado", sa.Text(), nullable=False),
        sa.Column("fuente_documento", sa.String(length=300), nullable=False),
        sa.Column("fuente_archivo", sa.String(length=200), nullable=False),
        sa.Column("fuente_pagina", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(
            ["subdimension_id"],
            ["subdimension_estandar.id"],
            name=op.f("fk_estandar_indicativo_subdimension_id_subdimension_estandar"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_estandar_indicativo")),
        sa.UniqueConstraint("codigo", name=op.f("uq_estandar_indicativo_codigo")),
    )
    op.create_index(
        op.f("ix_estandar_indicativo_subdimension_id"),
        "estandar_indicativo",
        ["subdimension_id"],
        unique=False,
    )

    dim_ids = {numero: nuevo_id() for numero, _ in DIMENSIONES}
    sub_ids = {numero: nuevo_id() for numero, _, _ in SUBDIMENSIONES}

    tabla_dim = sa.table(
        "dimension_estandar", sa.column("id"), sa.column("numero"), sa.column("nombre")
    )
    op.bulk_insert(
        tabla_dim,
        [
            {"id": dim_ids[numero], "numero": numero, "nombre": nombre}
            for numero, nombre in DIMENSIONES
        ],
    )

    tabla_sub = sa.table(
        "subdimension_estandar",
        sa.column("id"),
        sa.column("numero"),
        sa.column("nombre"),
        sa.column("dimension_id"),
    )
    op.bulk_insert(
        tabla_sub,
        [
            {
                "id": sub_ids[numero],
                "numero": numero,
                "nombre": nombre,
                "dimension_id": dim_ids[dimension],
            }
            for numero, nombre, dimension in SUBDIMENSIONES
        ],
    )

    tabla_est = sa.table(
        "estandar_indicativo",
        sa.column("id"),
        sa.column("codigo"),
        sa.column("subdimension_id"),
        sa.column("enunciado"),
        sa.column("fuente_documento"),
        sa.column("fuente_archivo"),
        sa.column("fuente_pagina"),
    )
    op.bulk_insert(
        tabla_est,
        [
            {
                "id": nuevo_id(),
                "codigo": codigo,
                "subdimension_id": sub_ids[subdimension],
                "enunciado": enunciado,
                "fuente_documento": FUENTE_DOCUMENTO,
                "fuente_archivo": FUENTE_ARCHIVO,
                "fuente_pagina": pagina,
            }
            for codigo, subdimension, enunciado, pagina in ESTANDARES
        ],
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_estandar_indicativo_subdimension_id"),
        table_name="estandar_indicativo",
    )
    op.drop_table("estandar_indicativo")
    op.drop_index(
        op.f("ix_subdimension_estandar_dimension_id"),
        table_name="subdimension_estandar",
    )
    op.drop_table("subdimension_estandar")
    op.drop_table("dimension_estandar")
