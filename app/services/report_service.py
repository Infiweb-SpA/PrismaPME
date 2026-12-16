import io
from html import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def numero_acta(reunion_id: int, anio_escolar: int | None) -> str:
    prefijo = anio_escolar if anio_escolar is not None else "S/A"
    return f"ACTA-{prefijo}-{reunion_id:04d}"


def generar_acta_pdf(
    *,
    numero: str,
    establecimiento_nombre: str,
    anio_escolar: int | None,
    plan_nombre: str,
    plan_vinculo: str | None,
    fecha: str,
    hora_inicio: str | None,
    hora_termino: str | None,
    lugar: str | None,
    temario: str | None,
    acuerdos: str | None,
    asistentes: list[dict[str, object]],
) -> bytes:
    """Genera el PDF del acta de una reunion de plan local usando ReportLab."""
    salida = io.BytesIO()
    documento = SimpleDocTemplate(
        salida,
        pagesize=letter,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=f"Acta de reunión {numero}",
    )
    estilos = getSampleStyleSheet()
    titulo = estilos["Title"]
    subtitulo = estilos["Heading2"]
    normal = estilos["Normal"]
    historia = [
        Paragraph(f"Acta de Reunión {escape(numero)}", titulo),
        Spacer(1, 0.4 * cm),
        Paragraph(
            f"<b>Establecimiento:</b> {escape(establecimiento_nombre)}"
            f"{f' · Año escolar {anio_escolar}' if anio_escolar else ''}",
            normal,
        ),
        Paragraph(f"<b>Plan local:</b> {escape(plan_nombre)}", normal),
    ]
    if plan_vinculo:
        historia.append(Paragraph(f"<b>Vínculo Plan Estratégico:</b> {escape(plan_vinculo)}", normal))
    historia.extend(
        [
            Paragraph(
                f"<b>Fecha:</b> {escape(fecha)}"
                f" · <b>Horario:</b> {(hora_inicio or '—')} - {(hora_termino or '—')}"
                f" · <b>Lugar:</b> {escape(lugar or '—')}",
                normal,
            ),
            Spacer(1, 0.35 * cm),
            Paragraph("Temario", subtitulo),
            Paragraph(escape(temario or "Sin temario registrado.").replace("\n", "<br/>"), normal),
            Spacer(1, 0.35 * cm),
            Paragraph("Acuerdos", subtitulo),
            Paragraph(escape(acuerdos or "Sin acuerdos registrados.").replace("\n", "<br/>"), normal),
            Spacer(1, 0.35 * cm),
            Paragraph("Asistentes y firmas", subtitulo),
        ]
    )
    filas: list[list[str]] = [["Nombre", "Cargo", "Asistencia", "Fecha de firma"]]
    for asistente in asistentes:
        firmo = bool(asistente.get("firmo"))
        filas.append(
            [
                str(asistente.get("nombre", "")),
                str(asistente.get("cargo", "") or "—"),
                "Firmó" if firmo else "Pendiente",
                str(asistente.get("fecha_firma", "") or "—"),
            ]
        )
    if len(filas) == 1:
        filas.append(["Sin asistentes registrados", "—", "—", "—"])
    tabla = Table(filas, colWidths=[5.5 * cm, 4 * cm, 2.8 * cm, 3.7 * cm])
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#334155")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ]
        )
    )
    historia.append(tabla)
    documento.build(historia)
    return salida.getvalue()
