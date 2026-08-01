"""Create polished model documentation PDF from the maintained Markdown source."""
from pathlib import Path
import html
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "MODEL_DOCUMENTATION.md"
TARGET = ROOT / "output" / "pdf" / "model_documentation.pdf"


def footer(canvas, doc):
    canvas.saveState(); canvas.setFillColor(colors.HexColor("#64748b")); canvas.setFont("Helvetica", 8)
    canvas.drawString(20*mm, 12*mm, "FRTB-Inspired Multi-Asset Market Risk Engine")
    canvas.drawRightString(190*mm, 12*mm, f"Page {doc.page}"); canvas.restoreState()


def build():
    text = SOURCE.read_text(encoding="utf-8")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Cover", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=26, leading=32, textColor=colors.HexColor("#0f3d5e"), alignment=TA_CENTER, spaceAfter=18))
    styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontSize=18, leading=22, textColor=colors.HexColor("#0f3d5e"), spaceBefore=12, spaceAfter=8))
    styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontSize=13, leading=17, textColor=colors.HexColor("#176b87"), spaceBefore=9, spaceAfter=5))
    styles.add(ParagraphStyle(name="BodyDoc", parent=styles["BodyText"], fontSize=9.5, leading=11, spaceAfter=1))
    doc = SimpleDocTemplate(str(TARGET), pagesize=A4, rightMargin=20*mm, leftMargin=20*mm, topMargin=20*mm, bottomMargin=20*mm, title="Model Documentation", author="Market Risk Engine")
    story = [Spacer(1,45*mm), Paragraph("FRTB-Inspired Multi-Asset<br/>Market Risk Engine", styles["Cover"]), Paragraph("Model Documentation and Validation", ParagraphStyle(name="Sub", parent=styles["Heading2"], alignment=TA_CENTER, textColor=colors.HexColor("#475569"))), Spacer(1,12*mm), Paragraph("Version 1.0 | Demonstrative internal risk framework | Not FRTB-compliant", ParagraphStyle(name="Meta", parent=styles["BodyText"], alignment=TA_CENTER, textColor=colors.HexColor("#64748b"))), PageBreak()]
    for raw in text.splitlines():
        line = raw.strip()
        if not line: story.append(Spacer(1,3*mm)); continue
        if line.startswith("# "): continue
        if line.startswith("## 5."):
            story.append(PageBreak())
        safe = html.escape(line.replace("**", ""))
        if line.startswith("## "): story.append(Paragraph(html.escape(line[3:]), styles["H1x"])); continue
        if line.startswith("### "): story.append(Paragraph(html.escape(line[4:]), styles["H2x"])); continue
        if line.startswith("- "): story.append(Paragraph("• " + html.escape(line[2:]), styles["BodyDoc"])); continue
        story.append(Paragraph(safe, styles["BodyDoc"]))
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(TARGET)


if __name__ == "__main__": build()
