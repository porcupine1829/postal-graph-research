#!/usr/bin/env python3
"""Render RESEARCH_REPORT.md as RESEARCH_REPORT.pdf (reportlab, no pandoc).

Run:  /tmp/pdfenv/bin/python make_pdf.py   (or any python with reportlab)
Regenerates the PDF from the Markdown source in this folder.
"""
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether,
                                PageBreak, PageTemplate, Paragraph, Spacer,
                                Table, TableStyle)

HERE = Path(__file__).parent
MD = HERE / "RESEARCH_REPORT.md"
OUT = HERE / "RESEARCH_REPORT.pdf"
FIG = HERE / "figures"

PAGE_W, PAGE_H = A4
MARGIN = 1.9 * cm
BODY_W = PAGE_W - 2 * MARGIN

styles = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=17,
                            leading=21, spaceAfter=6, textColor=colors.HexColor("#1a1a2e")),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=13.5,
                         leading=17, spaceBefore=14, spaceAfter=6,
                         textColor=colors.HexColor("#1a1a2e"), keepWithNext=True),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11.5,
                         leading=15, spaceBefore=11, spaceAfter=4,
                         textColor=colors.HexColor("#243447"), keepWithNext=True),
    "h3": ParagraphStyle("h3", fontName="Helvetica-BoldOblique", fontSize=10.5,
                         leading=14, spaceBefore=8, spaceAfter=3, keepWithNext=True),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=10,
                           leading=13.8, spaceAfter=5, alignment=0),
    "bullet": ParagraphStyle("bullet", parent=ParagraphStyle("b", fontName="Helvetica",
                            fontSize=10, leading=13.8, spaceAfter=3),
                            leftIndent=14, bulletIndent=4, spaceAfter=3),
    "caption": ParagraphStyle("caption", fontName="Helvetica-Oblique", fontSize=8.5,
                              leading=11, spaceBefore=2, spaceAfter=10,
                              textColor=colors.HexColor("#444444")),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=7.8, leading=10),
    "cell_b": ParagraphStyle("cell_b", fontName="Helvetica-Bold", fontSize=7.8, leading=10),
    "cell_h": ParagraphStyle("cell_h", fontName="Helvetica-Bold", fontSize=7.8,
                             leading=10, textColor=colors.white),
    "meta": ParagraphStyle("meta", fontName="Helvetica", fontSize=9.5,
                           leading=13, spaceAfter=2, textColor=colors.HexColor("#333333")),
}

FIGURES_AFTER = {
    "5.1": [("delivery_times.png", "Figure 1 — Mean delivery time by system and subgroup (central run).")],
    "5.3": [("sensitivity.png", "Figure 2 — Sensitivity grid: hybrid saving across hub cost, speed and shortcut radius.")],
    "5.4": [("pareto_shortcuts.png", "Figure 3 — Pareto concentration of hours saved across the 75 shortcuts."),
            ("map_shortcuts.png", "Figure 4 — Map of the 75 cross-boundary shortcuts on the real NSH/ICH network.")],
    "5.5": [("scale_economics.png", "Figure 5 — Unit cost per parcel vs network volume (economies of scale, RQ5).")],
}


def inline(text: str) -> str:
    """Markdown inline -> reportlab paragraph markup."""
    # Helvetica (WinAnsi) has no glyph for these: without this they render
    # as black squares in the PDF. Map them to plain-ASCII equivalents.
    # Order matters: handle the multi-char cases first.
    text = text.replace("₹/", "Rs/")
    text = text.replace("₹", "Rs ")
    text = text.replace("⊇", " superset of ")
    text = text.replace("⌈", "[").replace("⌉", "]")
    text = text.replace("⁻", "^-")
    for sup, plain in zip("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789"):
        text = text.replace(sup, plain)
    for sub, plain in zip("₀₁₂₃₄₅₆₇₈₉", "0123456789"):
        text = text.replace(sub, plain)
    text = text.replace("₊", "+").replace("₋", "-")
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", text)
    text = re.sub(r"`([^`]+)`", r"<font face='Courier' size='8.5'>\1</font>", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)  # links -> text
    return text


def split_row(line: str):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return cells


def build_table(lines):
    header = split_row(lines[0])
    rows = [split_row(l) for l in lines[2:] if l.strip().startswith("|")]
    n = len(header)
    data = [[Paragraph(inline(c), styles["cell_h"]) for c in header]]
    for r in rows:
        r = (r + [""] * n)[:n]
        data.append([Paragraph(inline(c), styles["cell"]) for c in r])
    widths = [BODY_W / n] * n
    # Widen first column for the wide Top-15 table, narrow the numeric ones.
    if n >= 7:
        widths = [BODY_W * w for w in
                  ([0.06, 0.30, 0.09, 0.09, 0.13, 0.15, 0.11, 0.07][:n])]
        widths[-1] += BODY_W - sum(widths)
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#243447")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f4f7")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b0b8c4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def figure_flowable(name, caption):
    path = FIG / name
    if not path.exists():
        return []
    img = Image(str(path))
    img._restrictSize(BODY_W, 13 * cm)
    img.hAlign = "CENTER"
    return [img, Paragraph(caption, styles["caption"])]


def parse(md_text):
    lines = md_text.splitlines()
    story = []
    i = 0
    buf = []

    def flush():
        if buf:
            text = " ".join(x.strip() for x in buf if x.strip())
            if text:
                story.append(Paragraph(inline(text), styles["body"]))
            buf.clear()

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("|") and i + 1 < len(lines) and set(lines[i + 1].strip()) <= set("|-: "):
            flush()
            tbl_lines = [line]
            i += 1
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            story.append(Spacer(1, 3))
            story.append(build_table(tbl_lines))
            story.append(Spacer(1, 6))
            continue
        if s.startswith("# "):
            flush()
            story.append(Paragraph(inline(s[2:]), styles["title"]))
            story.append(Paragraph("Jinit Patel — 4 December 2026", styles["meta"]))
            i += 1
            continue
        if s.startswith("## "):
            flush()
            story.append(Paragraph(inline(s[3:]), styles["h1"]))
            i += 1
            continue
        if s.startswith("### "):
            flush()
            story.append(Paragraph(inline(s[4:]), styles["h2"]))
            i += 1
            continue
        if s.startswith("#### "):
            flush()
            story.append(Paragraph(inline(s[5:]), styles["h3"]))
            i += 1
            continue
        if s == "---":
            flush()
            story.append(Spacer(1, 6))
            i += 1
            continue
        if s.startswith("- ") or s.startswith("* "):
            flush()
            story.append(Paragraph(inline(s[2:]), styles["bullet"], bulletText="•"))
            i += 1
            continue
        if re.match(r"^\d+\. ", s):
            flush()
            num, rest = s.split(". ", 1)
            story.append(Paragraph(inline(rest), styles["bullet"], bulletText=num + "."))
            i += 1
            continue
        if s.startswith("**Author:**") or s.startswith("**Date:**") or s.startswith("**Status:**"):
            flush()
            story.append(Paragraph(inline(s), styles["meta"]))
            i += 1
            continue
        if not s:
            flush()
            i += 1
            continue
        buf.append(line)
        # Insert figures right after the section whose heading just opened.
        i += 1
    flush()
    # Figures: insert after the matching section heading paragraph.
    out = []
    for el in story:
        out.append(el)
        if isinstance(el, Paragraph) and el.style.name == "h2":
            text = el.getPlainText()
            for key, figs in FIGURES_AFTER.items():
                if text.startswith(key + " ") or text.startswith(key + "."):
                    for name, cap in figs:
                        out.extend(figure_flowable(name, cap))
    return out


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(MARGIN, 1.1 * cm,
                      "Cross-Boundary Shortcuts in a Hub-and-Spoke Postal Network — Jinit Patel, 4 Dec 2026")
    canvas.drawRightString(PAGE_W - MARGIN, 1.1 * cm, f"Page {doc.page}")
    canvas.restoreState()


def main():
    story = parse(MD.read_text(encoding="utf-8"))
    doc = BaseDocTemplate(str(OUT), pagesize=A4,
                          leftMargin=MARGIN, rightMargin=MARGIN,
                          topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                          title="Cross-Boundary Shortcuts in a Hub-and-Spoke Postal Network",
                          author="Jinit Patel")
    frame = Frame(MARGIN, 1.8 * cm, BODY_W, PAGE_H - 3.6 * cm, id="main")
    doc.addPageTemplates([PageTemplate(id="all", frames=[frame], onPage=footer)])
    doc.build(story)
    print(f"Wrote {OUT} ({OUT.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
