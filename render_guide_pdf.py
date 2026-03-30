from pathlib import Path
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "levfin_rerecruiting_guide.md"
OUTPUT = ROOT / "levfin_rerecruiting_guide.pdf"


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="TitleCustom",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=19,
            leading=24,
            textColor=colors.HexColor("#132238"),
            spaceAfter=16,
            alignment=TA_CENTER,
        )
    )
    styles.add(
        ParagraphStyle(
            name="H1Custom",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=19,
            textColor=colors.HexColor("#132238"),
            spaceBefore=12,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="H2Custom",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12.5,
            leading=16,
            textColor=colors.HexColor("#1E3A5F"),
            spaceBefore=10,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="H3Custom",
            parent=styles["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=colors.HexColor("#34577A"),
            spaceBefore=8,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyCustom",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=10.2,
            leading=14,
            textColor=colors.HexColor("#222222"),
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SmallCustom",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=8.6,
            leading=11,
            textColor=colors.HexColor("#444444"),
            spaceAfter=4,
        )
    )
    return styles


def escape_text(text: str) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\[([0-9]+)\]", r"<super>[\1]</super>", text)
    text = re.sub(r"`([^`]+)`", r"<font name='Courier'>\1</font>", text)
    return text


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 9)
    canvas.setFillColor(colors.HexColor("#556270"))
    canvas.drawRightString(doc.pagesize[0] - 0.6 * inch, 0.45 * inch, f"Page {doc.page}")
    canvas.restoreState()


def render_markdown(source_text: str):
    styles = build_styles()
    story = []
    bullet_buffer = []
    numbered_buffer = []

    def flush_bullets():
        nonlocal bullet_buffer
        if bullet_buffer:
            items = [
                ListItem(Paragraph(escape_text(item), styles["BodyCustom"]), leftIndent=10)
                for item in bullet_buffer
            ]
            story.append(
                ListFlowable(
                    items,
                    bulletType="bullet",
                    start="circle",
                    leftIndent=18,
                    bulletFontName="Helvetica",
                )
            )
            story.append(Spacer(1, 0.08 * inch))
            bullet_buffer = []

    def flush_numbered():
        nonlocal numbered_buffer
        if numbered_buffer:
            items = [
                ListItem(Paragraph(escape_text(item), styles["BodyCustom"]), value=index + 1)
                for index, item in enumerate(numbered_buffer)
            ]
            story.append(
                ListFlowable(
                    items,
                    bulletType="1",
                    leftIndent=18,
                    bulletFontName="Helvetica",
                )
            )
            story.append(Spacer(1, 0.08 * inch))
            numbered_buffer = []

    lines = source_text.splitlines()
    for line in lines:
        stripped = line.strip()

        if not stripped:
            flush_bullets()
            flush_numbered()
            continue

        if stripped == "---":
            flush_bullets()
            flush_numbered()
            story.append(PageBreak())
            continue

        if stripped.startswith("- "):
            flush_numbered()
            bullet_buffer.append(stripped[2:].strip())
            continue

        if re.match(r"^\d+\.\s+", stripped):
            flush_bullets()
            numbered_buffer.append(re.sub(r"^\d+\.\s+", "", stripped))
            continue

        flush_bullets()
        flush_numbered()

        if stripped.startswith("# "):
            story.append(Paragraph(escape_text(stripped[2:]), styles["TitleCustom"]))
        elif stripped.startswith("## "):
            story.append(Paragraph(escape_text(stripped[3:]), styles["H1Custom"]))
        elif stripped.startswith("### "):
            story.append(Paragraph(escape_text(stripped[4:]), styles["H2Custom"]))
        elif stripped.startswith("#### "):
            story.append(Paragraph(escape_text(stripped[5:]), styles["H3Custom"]))
        elif stripped.startswith("[") and "] http" in stripped:
            story.append(Paragraph(escape_text(stripped), styles["SmallCustom"]))
        else:
            style = styles["SmallCustom"] if stripped.startswith("Prepared for:") or stripped.startswith("Date basis:") else styles["BodyCustom"]
            story.append(Paragraph(escape_text(stripped), style))

    flush_bullets()
    flush_numbered()
    return story


def main():
    source_text = SOURCE.read_text(encoding="utf-8")
    story = render_markdown(source_text)

    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=LETTER,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
        title="Rerecruiting Guide - Wells Fargo LevFin to Bulge Bracket LevFin",
        author="OpenAI Codex",
    )
    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)


if __name__ == "__main__":
    main()
