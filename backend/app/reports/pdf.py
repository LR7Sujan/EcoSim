import io
import re
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import reportlab
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import CondPageBreak, LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

from ..scenario_schemas import SavedScenario
from .exports import HYPOTHETICAL, INDICATORS, QUALITY_LABELS, decimal_text

EMERALD = colors.HexColor("#075D46")
INK = colors.HexColor("#182F27")
MUTED = colors.HexColor("#415A51")
LINE = colors.HexColor("#D6E4DD")
LIGHT = colors.HexColor("#EFF6F2")
MARGIN = 45

# These TrueType fonts ship with ReportLab, so report generation is portable.
font_dir = Path(reportlab.__file__).parent / "fonts"
pdfmetrics.registerFont(TTFont("EcoBody", str(font_dir / "Vera.ttf")))
pdfmetrics.registerFont(TTFont("EcoBold", str(font_dir / "VeraBd.ttf")))

BODY = ParagraphStyle("body", fontName="EcoBody", fontSize=9.5, leading=13, textColor=INK, spaceAfter=4)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.2, leading=11.5, textColor=MUTED)
CELL = ParagraphStyle("cell", parent=SMALL, textColor=INK, spaceAfter=0)
HEADER = ParagraphStyle("header", parent=CELL, fontName="EcoBold", textColor=colors.white, alignment=TA_LEFT)
SECTION = ParagraphStyle("section", parent=BODY, fontName="EcoBold", fontSize=13, leading=17,
                         textColor=EMERALD, spaceBefore=11, spaceAfter=5, keepWithNext=True)
TITLE = ParagraphStyle("title", parent=BODY, fontName="EcoBold", fontSize=25, leading=30, spaceAfter=6)
SUBTITLE = ParagraphStyle("subtitle", parent=BODY, fontSize=12, leading=16, textColor=EMERALD)
ITEM = ParagraphStyle("item", parent=BODY, fontName="EcoBold", keepWithNext=True, spaceAfter=1, spaceBefore=3)


def xml_text(value: str) -> str:
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", value)
    return escape(text).replace("\n", "<br/>")


def p(value: str, style: ParagraphStyle = BODY) -> Paragraph:
    return Paragraph(xml_text(value), style)


def table(headers: list[str], rows: list[list[str | Paragraph]], widths: list[int]) -> LongTable:
    values = [[p(label, HEADER) for label in headers]]
    values.extend([value if isinstance(value, Paragraph) else p(value, CELL) for value in row] for row in rows)
    result = LongTable(values, colWidths=widths, repeatRows=1, splitInRow=1, hAlign="LEFT")
    result.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), EMERALD),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), (LIGHT, colors.white)),
        ("LINEBELOW", (0, 1), (-1, -1), 0.45, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return result


def decorate_page(canvas, document) -> None:
    width, height = document.pagesize
    canvas.saveState()
    canvas.setFillColor(EMERALD)
    canvas.rect(MARGIN, height - 43, 8, 8, fill=1, stroke=0)
    canvas.setFont("EcoBold", 10)
    canvas.drawString(MARGIN + 15, height - 43, "EcoSim")
    canvas.setFont("EcoBody", 8)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(width - MARGIN, height - 43, "ENVIRONMENTAL SCENARIO REPORT")
    canvas.setStrokeColor(LINE)
    canvas.line(MARGIN, height - 53, width - MARGIN, height - 53)
    canvas.line(MARGIN, 47, width - MARGIN, 47)
    canvas.drawString(MARGIN, 32, "EcoSim | Academic scenario analysis")
    canvas.drawRightString(width - MARGIN, 32, f"Page {document.page}")
    canvas.restoreState()


def build_pdf(saved: SavedScenario, generated_at: datetime) -> bytes:
    run = saved.simulation
    snapshot = run.baseline_snapshot
    region = ", ".join(filter(None, (snapshot.region.name, snapshot.region.state, snapshot.region.country)))
    source_rows = []
    result_rows = []
    assumption_rows = []
    for indicator, (label, assumption, assumption_unit) in INDICATORS.items():
        if indicator not in run.results:
            continue
        record = snapshot.indicators[indicator]
        result = run.results[indicator]
        relative = result.relative_change_percent
        source = xml_text(record.source)
        if record.source_url.startswith(("https://", "http://")):
            source = f'<a href={quoteattr(record.source_url)} color="#075D46"><u>{source}</u></a>'
        notes = "<br/>" + xml_text(record.notes) if record.notes else ""
        provenance = Paragraph(source + notes, CELL)
        source_rows.append([label, record.observation_period, "\n".join(filter(None, (QUALITY_LABELS[record.data_quality], record.scope))), provenance])
        result_rows.append([
            f"{label} ({result.unit})", decimal_text(record.value), decimal_text(result.projected_value),
            f"{decimal_text(result.absolute_change)} {result.absolute_unit}",
            "Unavailable" if relative is None else f"{decimal_text(relative)}%",
        ])
        assumption_rows.append([label, f"{decimal_text(getattr(run.assumptions, assumption))} {assumption_unit}"])

    story = [
        p("Environmental Scenario Report", TITLE),
        p(run.scenario_name, SUBTITLE),
        p(f"Region: {region} | Target year: {run.target_year}"),
        p(f"Generated: {generated_at:%d %B %Y, %H:%M UTC} | Model: {run.model.version}", SMALL),
        p(f"Simulation ID: {saved.id}", SMALL),
        p(HYPOTHETICAL),
        *([p("Unavailable indicators: " + ", ".join(snapshot.missing_indicators), SMALL)] if snapshot.missing_indicators else []),
        *([p(f"User acknowledged substitute baseline: {snapshot.selection.substitute}", SMALL)]
          if snapshot.selection and snapshot.selection.substitute else []),
        p("Dataset sources and observation periods", SECTION),
        table(["Indicator", "Period", "Quality and coverage", "Dataset provenance"], source_rows, [94, 61, 108, 230]),
        p("Scenario assumptions and formulas", SECTION),
        table(["Indicator", "User-defined change"], assumption_rows, [235, 258]),
        Spacer(1, 5),
        *[p(formula.replace("_", " "), SMALL) for formula in run.model.formulas.values()],
        p("Baseline versus scenario", SECTION),
        table(["Indicator", "Baseline", "Projected", "Absolute change", "Relative change"], result_rows, [108, 59, 68, 108, 150]),
        CondPageBreak(260),
        p("Interpretation and next steps", TITLE),
        p(run.model.difference_definition, SMALL),
        p("Environmental implications", SECTION),
    ]
    for insight in run.insights.indicators:
        story.extend([p(insight.status, ITEM), p(f"{insight.summary} {insight.explanation}")])
    story.append(p("Sustainability recommendations", SECTION))
    if run.insights.recommendations:
        for recommendation in run.insights.recommendations:
            story.extend([p(recommendation.title, ITEM), p(recommendation.action)])
    else:
        story.append(p("The indicator values match the baseline. No actions were triggered by the scenario."))
    story.extend([
        p("Model limitations", SECTION),
        p(run.model.target_year_role),
        *[p(f"• {limitation}") for limitation in run.model.limitations],
        p("Conclusion", SECTION),
        p("The reported differences show what follows from the selected assumptions and stored baseline. "
          "Use them to discuss possible responses and what additional local evidence would be needed."),
    ])
    stream = io.BytesIO()
    doc = SimpleDocTemplate(
        stream, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=65, bottomMargin=58, title="EcoSim Environmental Scenario Report",
        author="EcoSim", subject="Saved hypothetical environmental scenario",
    )
    doc.build(story, onFirstPage=decorate_page, onLaterPages=decorate_page)
    return stream.getvalue()
