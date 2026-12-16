# ruff: noqa: E501
import argparse
import csv
import unicodedata

from sqlalchemy.orm import Session

from app.models.pme import CatalogoBuenaPractica

# Estrategias base de ejemplo; pueden reemplazarse o completarse con el libro
# de Buenas Practicas Docentes mediante `python -m app.seeds.seed_buenas_practicas --csv archivo.csv`.
BUENAS_PRACTICAS: list[tuple[str, str, str, str, str]] = [
    (
        "BP-01",
        "Liderazgo",
        "Consejo de liderazgo con foco en aprendizajes",
        "Reuniones breves y periodicas del equipo directivo para revisar datos de aprendizaje, acordar prioridades y hacer seguimiento de los compromisos.",
        "Acta con acuerdos y responsables; seguimiento quincenal de indicadores priorizados.",
    ),
    (
        "BP-02",
        "Liderazgo",
        "Carta de navegacion del plan de mejoramiento",
        "Socializacion visual del plan anual, sus metas y responsables para que la comunidad educativa conozca el rumbo y monitoree avances.",
        "Plan visible en espacios comunes; evidencia de retroalimentacion a los equipos.",
    ),
    (
        "BP-03",
        "Gestion pedagogica",
        "Planificacion integrada con foco en habilidades",
        "Diseno colectivo de planificaciones que articulan objetivos de aprendizaje, habilidades y evaluacion formativa.",
        "Planificaciones con indicadores de evaluacion; retroalimentacion UTP documentada.",
    ),
    (
        "BP-04",
        "Gestion pedagogica",
        "Acompanamiento de aula entre pares",
        "Observacion de clases entre docentes con pauta comun y conversacion pedagógica posterior para acordar acciones de mejora.",
        "Pauta de observacion consensuada; registros de retroalimentacion y acuerdos.",
    ),
    (
        "BP-05",
        "Formacion y convivencia",
        "Rutina diaria de convivencia positiva",
        "Espacios breves al inicio de la jornada para reconocer logros, resolver conflictos y reforzar acuerdos de convivencia.",
        "Registro de acuerdos de curso; disminucion de incidencias y participacion estudiantil.",
    ),
    (
        "BP-06",
        "Formacion y convivencia",
        "Consejo escolar con voz estudiantil",
        "Instancia periodic de participacion donde estudiantes y adultos proponen mejoras para la convivencia y el aprendizaje.",
        "Actas con propuestas estudiantiles; seguimiento a compromisos asumidos.",
    ),
    (
        "BP-07",
        "Gestion de recursos",
        "Uso pedagogico de recursos SEP con evidencia",
        "Priorizacion participativa de recursos SEP vinculados a las acciones del PME, con registro de compras y evidencias de uso en aula.",
        "Inventario y evidencias de uso; rendicion vinculada a acciones PME.",
    ),
    (
        "BP-08",
        "Gestion de recursos",
        "Gestion de datos para la toma de decisiones",
        "Registro ordenado de asistencia, resultados y evaluaciones para analizar avances por curso y ajustar la ensenanza.",
        "Tablero actualizado por curso; actas de analisis de resultados.",
    ),
]


def _normalizar_header(valor: str) -> str:
    texto = unicodedata.normalize("NFKD", valor or "").encode("ascii", "ignore").decode("ascii")
    return texto.strip().lower().replace(" ", "_")


def _upsert(db: Session, codigo: str, capitulo: str, titulo: str, descripcion: str, indicadores: str | None) -> bool:
    existente = db.query(CatalogoBuenaPractica).filter(CatalogoBuenaPractica.codigo == codigo).first()
    if existente is None:
        db.add(
            CatalogoBuenaPractica(
                codigo=codigo,
                capitulo_dimension=capitulo,
                titulo=titulo,
                descripcion=descripcion,
                indicadores_observacion=indicadores,
            )
        )
        return True
    existente.capitulo_dimension = capitulo
    existente.titulo = titulo
    existente.descripcion = descripcion
    existente.indicadores_observacion = indicadores
    return False


def seed_buenas_practicas(db: Session) -> int:
    creados = 0
    for codigo, capitulo, titulo, descripcion, indicadores in BUENAS_PRACTICAS:
        if _upsert(db, codigo, capitulo, titulo, descripcion, indicadores):
            creados += 1
    db.commit()
    return creados


def cargar_desde_csv(db: Session, ruta: str) -> int:
    with open(ruta, newline="", encoding="utf-8-sig") as archivo:
        lector = csv.DictReader(archivo)
        if not lector.fieldnames:
            raise ValueError("El CSV no tiene encabezados.")
        encabezados = {_normalizar_header(c): c for c in lector.fieldnames}
        obligatorios = ["codigo", "capitulo_dimension", "titulo", "descripcion"]
        faltantes = [c for c in obligatorios if c not in encabezados]
        if faltantes:
            raise ValueError("Faltan columnas obligatorias: " + ", ".join(faltantes))
        procesados = 0
        for fila in lector:
            codigo = (fila.get(encabezados["codigo"]) or "").strip()
            if not codigo:
                continue
            _upsert(
                db,
                codigo,
                (fila.get(encabezados["capitulo_dimension"]) or "").strip(),
                (fila.get(encabezados["titulo"]) or "").strip(),
                (fila.get(encabezados["descripcion"]) or "").strip(),
                (fila.get(encabezados.get("indicadores_observacion", "")) or "").strip() or None,
            )
            procesados += 1
    db.commit()
    return procesados


if __name__ == "__main__":
    from app.core.database import SessionLocal

    parser = argparse.ArgumentParser(description="Carga el catalogo de Buenas Practicas Docentes.")
    parser.add_argument(
        "--csv",
        help="Ruta a un CSV con columnas codigo, capitulo_dimension, titulo, descripcion, indicadores_observacion",
    )
    args = parser.parse_args()
    db = SessionLocal()
    try:
        if args.csv:
            print(f"Buenas practicas cargadas desde CSV: {cargar_desde_csv(db, args.csv)}")
        else:
            print(f"Buenas practicas base sembradas: {seed_buenas_practicas(db)}")
    finally:
        db.close()
