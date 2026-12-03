#!/usr/bin/env python3
"""Build the DSC-5003 presentation deck with python-pptx.

Classic academic conference / LaTeX-Beamer style (zero blue):
  - Pure white canvas (#FFFFFF) for maximum projection and video sharpness.
  - High-contrast near-black ink (#111111 / #1F2328) with crisp hairline rules.
  - Classic academic typography bundled in PowerPoint on macOS and Windows:
      * Cambria (academic serif) for slide titles, cover, and math formulas.
      * Arial (high-legibility sans-serif) for body text, labels, and tables.
      * Consolas strictly for Big-O complexities and commit hashes.
  - Booktabs-style academic three-line tables (thick top/bottom rules, crisp
    midrule under bold header, zero vertical gridlines).
  - Restrained two-color semantic emphasis:
      * Academic Cardinal Crimson (#991B1B, tint #FEF2F2) for core claims,
        key takeaways, warnings, and discrepancies.
      * Deep Forest Green (#166534, tint #F0FDF4) for winning/verified metrics.

14 slides (standalone roadmap removed; concise section indicator in header).
Measured numbers are read directly from results CSVs and speaker notes are
synced from presentation/script.md.

Run from the repository root with a Python that has python-pptx and pillow:
    python3 presentation/build_ppt.py
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation" / "DSC5003-presentation.pptx"

# Classic Academic Beamer palette (pure white, high contrast, zero blue)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)       # pure crisp white canvas
PANEL_BG = RGBColor(0xF7, 0xF7, 0xF5)    # subtle academic theorem-box fill
ROW_ALT = RGBColor(0xFA, 0xFA, 0xF8)     # ultra-subtle alternating row
RULE_LIGHT = RGBColor(0xD4, 0xD4, 0xD8)  # crisp light gray hairline
RULE_DARK = RGBColor(0x27, 0x27, 0x2A)   # strong academic booktabs rule
INK = RGBColor(0x11, 0x11, 0x11)         # sharp black headings & numbers
BODY = RGBColor(0x1F, 0x23, 0x28)        # crisp high-contrast body text
MUTED = RGBColor(0x52, 0x52, 0x5B)       # readable secondary metadata

# Restrained semantic accents (academic crimson + forest green, zero blue)
CRIMSON = RGBColor(0x99, 0x1B, 0x1B)     # academic cardinal crimson
CRIMSON_SOFT = RGBColor(0xFE, 0xF2, 0xF2)
CRIMSON_RULE = RGBColor(0xFC, 0xA5, 0xA5)
GREEN = RGBColor(0x16, 0x65, 0x34)       # deep academic forest green
GREEN_SOFT = RGBColor(0xF0, 0xFD, 0xF4)
GREEN_RULE = RGBColor(0x86, 0xEF, 0xAC)

# High-clarity classic academic fonts (bundled in PowerPoint on macOS & Windows)
SERIF = "Cambria"
SANS = "Arial"
MONO = "Consolas"

SLIDE_W = 13.333
SLIDE_H = 7.5
TOTAL = 14

TRUTH_COUNTS = {"d1_restaurants": 89, "d2_abt_buy": 1076, "cora_large_variant": 62891}


def read_csv(name: str) -> list[dict[str, str]]:
    with (ROOT / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


BASELINE = read_csv("results/fixed_baseline_metrics.csv")


def baseline_recall(dataset: str) -> dict[str, float]:
    selected = [
        r for r in BASELINE
        if r["dataset"] == dataset and int(r["budget"]) == TRUTH_COUNTS[dataset]
    ]
    return {r["strategy"]: float(r["recall"]) for r in selected}


def image_size(path: Path) -> tuple[int, int]:
    with Image.open(path) as image:
        return image.size


# ---------------------------------------------------------------------------
# Flat academic XML & shape helpers (zero drop shadows)
# ---------------------------------------------------------------------------

def disable_shadow(shape) -> None:
    shape.shadow.inherit = False
    sp_pr = shape._element.find(qn("p:spPr"))
    if sp_pr is None:
        return
    for existing in sp_pr.findall(qn("a:effectLst")):
        sp_pr.remove(existing)
    sp_pr.append(OxmlElement("a:effectLst"))


def set_cell_margins(cell, left=10, right=10, top=6, bottom=6) -> None:
    cell.margin_left = Pt(left)
    cell.margin_right = Pt(right)
    cell.margin_top = Pt(top)
    cell.margin_bottom = Pt(bottom)


def set_booktabs_borders(cell, top_hex=None, top_pt=1.25, bottom_hex=None, bottom_pt=0.75) -> None:
    """Apply LaTeX booktabs-style horizontal rules (zero vertical gridlines)."""
    tc_pr = cell._tc.get_or_add_tcPr()
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        for old in tc_pr.findall(qn(f"a:{edge}")):
            tc_pr.remove(old)
        ln = OxmlElement(f"a:{edge}")
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        if edge == "lnT" and top_hex:
            ln.set("w", str(int(top_pt * 12700)))
            solid = OxmlElement("a:solidFill")
            srgb = OxmlElement("a:srgbClr")
            srgb.set("val", top_hex)
            solid.append(srgb)
            ln.append(solid)
        elif edge == "lnB" and bottom_hex:
            ln.set("w", str(int(bottom_pt * 12700)))
            solid = OxmlElement("a:solidFill")
            srgb = OxmlElement("a:srgbClr")
            srgb.set("val", bottom_hex)
            solid.append(srgb)
            ln.append(solid)
        else:
            ln.set("w", "0")
            ln.append(OxmlElement("a:noFill"))
        tc_pr.append(ln)


def set_hanging_indent(paragraph, indent_in: float = 0.22) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    emu = int(indent_in * 914400)
    p_pr.set("marL", str(emu))
    p_pr.set("indent", str(-emu))


def add_rect(slide, x, y, w, h, fill_color, border_color=None, border_pt=0.75):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
    else:
        shape.line.fill.background()
    disable_shadow(shape)
    return shape


def add_box(slide, x, y, w, h, fill=PANEL_BG, border=RULE_LIGHT, accent_color=None, accent_side="left", accent_w=0.055):
    """Academic theorem / callout box with optional crisp left or top rule."""
    box = add_rect(slide, x, y, w, h, fill, border_color=border, border_pt=0.75)
    if accent_color is not None:
        if accent_side == "left":
            add_rect(slide, x, y, accent_w, h, accent_color)
        elif accent_side == "top":
            add_rect(slide, x, y, w, accent_w, accent_color)
    return box


def add_text(
    slide,
    text,
    x,
    y,
    w,
    h,
    size=15,
    font=SANS,
    bold=False,
    italic=False,
    color=BODY,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    line_spacing=1.22,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = valign
    frame.margin_left = Pt(2)
    frame.margin_right = Pt(2)
    frame.margin_top = Pt(1)
    frame.margin_bottom = Pt(1)
    p = frame.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.name = font
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return box


def add_bullets(
    slide,
    items,
    x,
    y,
    w,
    h,
    size=15,
    space_after=11,
    line_spacing=1.24,
    marker_color=CRIMSON,
    text_color=BODY,
    lead_color=INK,
    marker="- ",
    indent_in=0.14,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = Pt(2)
    frame.margin_right = Pt(2)
    frame.margin_top = Pt(1)
    frame.margin_bottom = Pt(1)
    for idx, item in enumerate(items):
        p = frame.paragraphs[0] if idx == 0 else frame.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = line_spacing
        set_hanging_indent(p, indent_in)

        mrun = p.add_run()
        mrun.text = marker
        mrun.font.size = Pt(size)
        mrun.font.name = SANS
        mrun.font.bold = True
        mrun.font.color.rgb = marker_color

        if isinstance(item, tuple):
            lead, body = item
            lrun = p.add_run()
            lrun.text = lead
            lrun.font.size = Pt(size)
            lrun.font.name = SANS
            lrun.font.bold = True
            lrun.font.color.rgb = lead_color

            brun = p.add_run()
            brun.text = body
            brun.font.size = Pt(size)
            brun.font.name = SANS
            brun.font.color.rgb = text_color
        else:
            brun = p.add_run()
            brun.text = item
            brun.font.size = Pt(size)
            brun.font.name = SANS
            brun.font.color.rgb = text_color
    return box


def add_chevron(slide, cx, cy, w=0.13, h=0.20, color=MUTED):
    shape = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(cx), Inches(cy), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    disable_shadow(shape)
    return shape


def add_booktabs_table(
    slide,
    rows,
    x,
    y,
    w,
    col_widths,
    row_h=0.58,
    header_h=0.50,
    size=14,
    col_aligns=None,
    mono_cols=(),
    bold_cols=(),
    highlight_cells=None,
):
    """LaTeX booktabs three-line academic table: toprule, midrule, bottomrule."""
    n_rows = len(rows)
    n_cols = len(rows[0])
    total_h = header_h + row_h * (n_rows - 1)
    shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(total_h))
    table = shape.table
    for c, cw in enumerate(col_widths):
        table.columns[c].width = Inches(cw)
    table.rows[0].height = Inches(header_h)
    for r in range(1, n_rows):
        table.rows[r].height = Inches(row_h)

    highlight_cells = highlight_cells or {}
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = table.cell(i, j)
            cell.text = ""
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            set_cell_margins(cell, left=10, right=10, top=6, bottom=6)

            if i == 0:
                set_booktabs_borders(cell, top_hex="111111", top_pt=1.6, bottom_hex="111111", bottom_pt=1.0)
            elif i == n_rows - 1:
                set_booktabs_borders(cell, bottom_hex="111111", bottom_pt=1.6)
            else:
                set_booktabs_borders(cell, bottom_hex="E4E4E7", bottom_pt=0.6)

            p = cell.text_frame.paragraphs[0]
            p.line_spacing = 1.08
            p.alignment = col_aligns[j] if (col_aligns and j < len(col_aligns)) else PP_ALIGN.CENTER

            run = p.add_run()
            run.text = str(val)
            if i == 0:
                run.font.size = Pt(size)
                run.font.name = SANS
                run.font.bold = True
                run.font.color.rgb = INK
                cell.fill.solid()
                cell.fill.fore_color.rgb = PANEL_BG
            else:
                is_mono = j in mono_cols
                run.font.size = Pt(size - 0.5 if is_mono else size)
                run.font.name = MONO if is_mono else SANS
                run.font.bold = (j in bold_cols)
                run.font.color.rgb = INK if j in bold_cols else BODY
                cell.fill.solid()
                cell.fill.fore_color.rgb = WHITE if i % 2 == 1 else ROW_ALT

                if (i, j) in highlight_cells:
                    bg_rgb, fg_rgb, is_bold = highlight_cells[(i, j)]
                    cell.fill.fore_color.rgb = bg_rgb
                    run.font.color.rgb = fg_rgb
                    run.font.bold = is_bold
    return shape


# ---------------------------------------------------------------------------
# Classic Academic Beamer Header, Footer, and Speaker Notes
# ---------------------------------------------------------------------------

def add_header(slide, title: str, section: str, presenter: str) -> None:
    # Subtle top academic crimson trim line
    add_rect(slide, 0, 0, SLIDE_W, 0.045, CRIMSON)

    # Section kicker (clean uppercase Arial)
    add_text(
        slide,
        section,
        x=0.65,
        y=0.22,
        w=8.5,
        h=0.24,
        size=10,
        font=SANS,
        bold=True,
        color=CRIMSON,
    )
    # Crisp academic Cambria serif title
    add_text(
        slide,
        title,
        x=0.65,
        y=0.48,
        w=9.4,
        h=0.56,
        size=25,
        font=SERIF,
        bold=True,
        color=INK,
        valign=MSO_ANCHOR.MIDDLE,
    )
    # Presenter on right
    if presenter:
        add_text(
            slide,
            presenter,
            x=10.05,
            y=0.60,
            w=2.63,
            h=0.34,
            size=12,
            font=SANS,
            color=MUTED,
            align=PP_ALIGN.RIGHT,
            valign=MSO_ANCHOR.MIDDLE,
        )
    # Crisp academic divider rule
    add_rect(slide, 0.65, 1.12, SLIDE_W - 1.30, 0.015, RULE_LIGHT)
    add_rect(slide, 0.65, 1.11, 1.15, 0.032, CRIMSON)


def add_footer(slide, page_no: int, section: str = "") -> None:
    add_rect(slide, 0.65, 7.00, SLIDE_W - 1.30, 0.012, RULE_LIGHT)
    add_text(
        slide,
        "Progressive Entity Matching  -  DSC-5003 Track 2",
        x=0.65,
        y=7.06,
        w=6.4,
        h=0.30,
        size=10,
        font=SANS,
        color=MUTED,
        align=PP_ALIGN.LEFT,
        valign=MSO_ANCHOR.MIDDLE,
    )
    if section:
        add_text(
            slide,
            section,
            x=7.0,
            y=7.06,
            w=4.0,
            h=0.30,
            size=9.5,
            font=SANS,
            color=MUTED,
            align=PP_ALIGN.CENTER,
            valign=MSO_ANCHOR.MIDDLE,
        )
    box = slide.shapes.add_textbox(Inches(11.30), Inches(7.06), Inches(1.38), Inches(0.30))
    frame = box.text_frame
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r1 = p.add_run()
    r1.text = f"{page_no:02d}"
    r1.font.size = Pt(10.5)
    r1.font.name = SANS
    r1.font.bold = True
    r1.font.color.rgb = CRIMSON
    r2 = p.add_run()
    r2.text = f" / {TOTAL:02d}"
    r2.font.size = Pt(10.5)
    r2.font.name = SANS
    r2.font.color.rgb = MUTED


def new_slide(prs, title: str, section: str, presenter: str, page_no: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = WHITE
    add_header(slide, title, section, presenter)
    add_footer(slide, page_no)
    return slide


def load_script_notes() -> dict[int, str]:
    script_path = ROOT / "presentation" / "script.md"
    if not script_path.exists():
        return {}
    notes: dict[int, str] = {}
    sections = re.split(r"\n(?=## )", script_path.read_text(encoding="utf-8"))
    for section in sections:
        header = section.splitlines()[0]
        match = re.search(r"Slide\s+(\d+):\s*(.+)", header)
        if not match:
            continue
        slide_no = int(match.group(1))
        title_and_time = match.group(2).strip()
        spoken_lines = []
        sources = []
        for line in section.splitlines()[1:]:
            if line.startswith("> "):
                spoken_lines.append(line[2:].strip())
            elif line.startswith("▶ "):
                spoken_lines.append("\nHandover: " + line[2:].strip())
            elif line.startswith("**Sources:** "):
                sources.append(line.removeprefix("**Sources:** "))
        notes[slide_no] = (
            f"[{title_and_time}]\n"
            + " ".join(l for l in spoken_lines if not l.startswith("\nHandover:"))
            + "".join(l for l in spoken_lines if l.startswith("\nHandover:"))
        )
        if sources:
            notes[slide_no] += "\n\nSources\n" + "\n".join(sources)
    return notes


SCRIPT_NOTES = load_script_notes()


# ---------------------------------------------------------------------------
# 14 Classic Academic Slides
# ---------------------------------------------------------------------------

def build_slide_01(prs) -> None:
    """Slide 1: Classic Centered Academic Title Slide (matching LaTeX report front matter)."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = WHITE

    # Crisp academic top and bottom crimson rules
    add_rect(slide, 0, 0, SLIDE_W, 0.08, CRIMSON)

    add_text(
        slide,
        "DSC-5003  |  TRACK 2: RESEARCH PAPER REPLICATION",
        x=0.80,
        y=0.78,
        w=11.73,
        h=0.30,
        size=11,
        font=SANS,
        bold=True,
        color=CRIMSON,
        align=PP_ALIGN.CENTER,
    )

    # Academic serif title + italic subtitle (mirrors report/latex/main.tex)
    add_text(
        slide,
        "Progressive Entity Matching",
        x=0.80,
        y=1.24,
        w=11.73,
        h=0.90,
        size=44,
        font=SERIF,
        bold=True,
        color=INK,
        align=PP_ALIGN.CENTER,
    )
    add_text(
        slide,
        "A Design Space Exploration - Focused Replication",
        x=0.80,
        y=2.16,
        w=11.73,
        h=0.52,
        size=22,
        font=SERIF,
        italic=True,
        color=CRIMSON,
        align=PP_ALIGN.CENTER,
    )

    # Centered crimson short rule
    add_rect(slide, (SLIDE_W - 2.4) / 2, 2.86, 2.4, 0.028, CRIMSON)

    # Paper citation
    add_text(
        slide,
        "Based on Maciejewski, Nikoletos, Papadakis & Velegrakis (2025)\nProceedings of the ACM on Management of Data (PACMMOD), 3(1), Article 65  -  SIGMOD 2025",
        x=1.00,
        y=3.08,
        w=11.33,
        h=0.76,
        size=13,
        font=SANS,
        color=MUTED,
        align=PP_ALIGN.CENTER,
        line_spacing=1.35,
    )

    # Clean academic author block (5 members centered in one crisp row)
    add_rect(slide, 1.10, 4.14, 11.13, 0.015, RULE_LIGHT)
    members = [
        ("PAN Haonian", "60029039"),
        ("WANG Yashi", "60926887"),
        ("LIN Zhijian", "60506371"),
        ("LI Yihui", "60451042"),
        ("SHEN Tao", "60797526"),
    ]
    mw = 2.15
    mgap = 0.095
    start_x = (SLIDE_W - (5 * mw + 4 * mgap)) / 2
    for idx, (name, sid) in enumerate(members):
        mx = start_x + idx * (mw + mgap)
        add_text(slide, name, mx, 4.38, mw, 0.36, size=15, font=SANS, bold=True, color=INK, align=PP_ALIGN.CENTER)
        add_text(slide, sid, mx, 4.74, mw, 0.28, size=11.5, font=SANS, color=MUTED, align=PP_ALIGN.CENTER)

    add_text(
        slide,
        "Course: DSC-5003 (Track 2)   |   Repository: github.com/kelvinhh/progressive_entity_matching",
        x=0.80,
        y=5.26,
        w=11.73,
        h=0.34,
        size=12,
        font=SANS,
        color=MUTED,
        align=PP_ALIGN.CENTER,
    )

    # Subtle bottom summary bar (classic academic metadata strip)
    add_box(slide, 1.10, 5.88, 11.13, 0.72, fill=PANEL_BG, border=RULE_LIGHT)
    summary_items = [
        ("3 + 1 Benchmarks", INK),
        ("4 Static Schedulers", INK),
        ("42-Setting Grid + Table 5 Replay", CRIMSON),
        ("Clean-Env Error: 0.0", GREEN),
    ]
    sw = 11.13 / 4
    for idx, (label, col) in enumerate(summary_items):
        sx = 1.10 + idx * sw
        add_text(slide, label, sx, 5.96, sw, 0.56, size=12.5, font=SANS, bold=True, color=col, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        if idx < 3:
            add_rect(slide, sx + sw, 6.06, 0.012, 0.36, RULE_LIGHT)

    add_footer(slide, 1)


def build_slide_02(prs) -> None:
    """Slide 2: Background & Problem Statement (PAN Haonian)."""
    slide = new_slide(prs, "Background & Problem Statement", "1. PROBLEM & SCOPE", "PAN Haonian", 2)

    blocks = [
        ("1. Entity Matching", "Identify records referring to the same real-world entity across sources (products, bibliographic entries, businesses).", INK),
        ("2. Quadratic Bottleneck", "Comparing every possible pair scales as O(n^2) and becomes prohibitive on real-world catalogs.", INK),
        ("3. Progressive Entity Matching", "Emit the most promising candidate pairs first so true matches are discovered continuously before any budget cutoff.", CRIMSON),
    ]
    for idx, (head, body, col) in enumerate(blocks):
        by = 1.50 + idx * 1.70
        add_text(slide, head, 0.65, by, 7.25, 0.34, size=16.5, font=SERIF, bold=True, color=col)
        add_text(slide, body, 0.65, by + 0.40, 7.25, 1.00, size=15.5, font=SANS, color=BODY, line_spacing=1.28)
        if idx < 2:
            add_rect(slide, 0.65, by + 1.48, 7.25, 0.012, RULE_LIGHT)

    # Right: Academic Research Question Theorem Box
    rx, ry, rw, rh = 8.32, 1.50, 4.36, 5.02
    add_box(slide, rx, ry, rw, rh, fill=CRIMSON_SOFT, border=CRIMSON_RULE, accent_color=CRIMSON, accent_side="top", accent_w=0.06)
    add_text(slide, "RESEARCH QUESTION", rx + 0.30, ry + 0.34, rw - 0.60, 0.28, size=11, font=SANS, bold=True, color=CRIMSON)
    add_text(
        slide,
        "How many true matches can we discover before the comparison budget runs out?",
        x=rx + 0.30,
        y=ry + 0.78,
        w=rw - 0.60,
        h=2.05,
        size=22,
        font=SERIF,
        bold=True,
        color=INK,
        line_spacing=1.30,
    )
    add_rect(slide, rx + 0.30, ry + 3.06, rw - 0.60, 0.014, CRIMSON_RULE)
    add_text(slide, "EVALUATION OBJECTIVE", rx + 0.30, ry + 3.30, rw - 0.60, 0.26, size=10.5, font=SANS, bold=True, color=CRIMSON)
    add_text(
        slide,
        "Progressive matching is an ordering problem: maximize Recall@B and fixed-budget progressive recall (PR@B).",
        x=rx + 0.30,
        y=ry + 3.64,
        w=rw - 0.60,
        h=1.12,
        size=14,
        font=SANS,
        color=BODY,
        line_spacing=1.28,
    )


def build_slide_03(prs) -> None:
    """Slide 3: Paper Design Space (PAN Haonian)."""
    slide = new_slide(prs, "Paper Design Space (SIGMOD 2025)", "1. PROBLEM & SCOPE", "PAN Haonian", 3)

    stages = [
        ("Stage 1", "Filtering", "Which pairs could match?", "Blocking,\nnearest-neighbor join", True),
        ("Stage 2", "Weighting", "How similar is each pair?", "TF-IDF cosine,\nembeddings", True),
        ("Stage 3", "Scheduling", "Which pair to compare next?", "EC, BFS, DFS,\nHybrid", True),
        ("Stage 4", "Matching", "Are the two records identical?", "Learned matcher,\nrules (oracle here)", False),
    ]
    cw, gap = 2.78, 0.30
    for idx, (num, title, question, examples, in_focus) in enumerate(stages):
        cx = 0.65 + idx * (cw + gap)
        cy = 1.48
        is_sched = (idx == 2)
        top_col = CRIMSON if is_sched else (RULE_DARK if in_focus else RULE_LIGHT)
        add_box(
            slide,
            cx,
            cy,
            cw,
            3.10,
            fill=CRIMSON_SOFT if is_sched else (WHITE if in_focus else PANEL_BG),
            border=CRIMSON_RULE if is_sched else RULE_LIGHT,
            accent_color=top_col,
            accent_side="top",
            accent_w=0.055 if is_sched else 0.035,
        )
        add_text(slide, num.upper(), cx + 0.20, cy + 0.18, cw - 0.40, 0.24, size=10, font=SANS, bold=True, color=CRIMSON if is_sched else MUTED)
        add_text(slide, title, cx + 0.20, cy + 0.44, cw - 0.40, 0.42, size=20, font=SERIF, bold=True, color=INK)
        add_rect(slide, cx + 0.20, cy + 0.94, cw - 0.40, 0.012, RULE_LIGHT)
        add_text(slide, "Question", cx + 0.20, cy + 1.06, cw - 0.40, 0.22, size=10, font=SANS, bold=True, color=MUTED)
        add_text(slide, question, cx + 0.20, cy + 1.32, cw - 0.40, 0.60, size=14.5, font=SANS, color=BODY, line_spacing=1.22)
        add_text(slide, "Examples", cx + 0.20, cy + 2.02, cw - 0.40, 0.22, size=10, font=SANS, bold=True, color=MUTED)
        add_text(slide, examples, cx + 0.20, cy + 2.28, cw - 0.40, 0.70, size=13.5, font=SANS, bold=is_sched, color=CRIMSON if is_sched else MUTED, line_spacing=1.22)

        if idx < 3:
            add_chevron(slide, cx + cw + 0.08, cy + 1.48, w=0.13, h=0.20, color=CRIMSON if idx == 1 else MUTED)

    add_box(slide, 0.65, 4.82, 12.03, 1.88, fill=PANEL_BG, border=RULE_LIGHT, accent_color=CRIMSON, accent_side="left")
    add_text(slide, "PAPER CONTRIBUTION & CONTROLLED REPLICATION FOCUS", 0.96, 4.98, 11.4, 0.26, size=10.5, font=SANS, bold=True, color=CRIMSON)
    add_bullets(
        slide,
        [
            ("Paper contribution: ", "a unified four-stage design-space framework and empirical study across 18 datasets (10 record linkage + 8 deduplication)."),
            ("Our approach: ", "change one stage at a time - a controlled Join-family pipeline (Stages 1-2) + four static schedulers (Stage 3) under an oracle verifier (Stage 4)."),
        ],
        x=0.96,
        y=5.32,
        w=11.42,
        h=1.26,
        size=13.5,
        space_after=8,
        line_spacing=1.22,
    )


def build_slide_04(prs) -> None:
    """Slide 4: Controlled Replication Scope (PAN Haonian)."""
    slide = new_slide(prs, "Controlled Replication Scope", "1. PROBLEM & SCOPE", "PAN Haonian", 4)

    add_text(slide, "In Scope: Controlled Subset", 0.65, 1.46, 6.85, 0.34, size=17, font=SERIF, bold=True, color=GREEN)
    add_rect(slide, 0.65, 1.86, 6.85, 0.025, GREEN)
    add_bullets(
        slide,
        [
            ("Join-family pipeline: ", "lightweight candidate generator paired with four static schedulers (EC, BFS, DFS, Hybrid)."),
            ("Controlled baseline: ", "all schedulers receive identical candidate pairs and edge weights within each configuration."),
            ("Oracle evaluation: ", "ground-truth labels simulate a perfect verifier, matching the paper's evaluation setting."),
            ("Effectiveness metrics: ", "Recall@B measures matches found by budget B; progressive recall rewards discovering them earlier."),
        ],
        x=0.65,
        y=2.10,
        w=6.85,
        h=3.40,
        size=15,
        space_after=14,
        line_spacing=1.26,
        marker_color=GREEN,
    )

    add_rect(slide, 7.86, 1.48, 0.012, 3.96, RULE_LIGHT)

    add_text(slide, "Out of Scope", 8.20, 1.46, 4.48, 0.34, size=17, font=SERIF, bold=True, color=MUTED)
    add_rect(slide, 8.20, 1.86, 4.48, 0.020, RULE_LIGHT)
    excluded = [
        ("Neural embeddings", "No dense transformer encoders or GPU ANN indices."),
        ("Learned verification", "No trained ML matcher; isolates ordering from classifier errors."),
        ("Full Blocking / Sorting space", "Focuses on one controlled Join-family baseline."),
        ("Streaming ingestion", "Static batch candidate graphs only."),
    ]
    for idx, (head, desc) in enumerate(excluded):
        ey = 2.10 + idx * 0.86
        add_text(slide, head, 8.20, ey, 4.48, 0.28, size=14, font=SANS, bold=True, color=INK)
        add_text(slide, desc, 8.20, ey + 0.28, 4.48, 0.48, size=13, font=SANS, color=MUTED, line_spacing=1.20)

    add_box(slide, 0.65, 5.78, 12.03, 0.80, fill=CRIMSON_SOFT, border=CRIMSON_RULE, accent_color=CRIMSON, accent_side="left")
    add_text(
        slide,
        "Why isolate scheduling?  Holding candidates and weights fixed separates ordering quality from upstream changes.",
        x=0.96,
        y=5.86,
        w=11.45,
        h=0.64,
        size=14,
        font=SANS,
        bold=True,
        color=INK,
        valign=MSO_ANCHOR.MIDDLE,
    )


def build_slide_05(prs) -> None:
    """Slide 5: Candidate Generation & Weighting (PAN Haonian)."""
    slide = new_slide(prs, "Candidate Generation & Weighting", "1. PROBLEM & SCOPE", "PAN Haonian", 5)

    steps = [
        ("Step 1", "Normalize", "NFKC, case folding, whitespace collapse; concatenate attributes and drop IDs."),
        ("Step 2", "Char n-grams", "Extract character 3-grams or 5-grams over normalized record text."),
        ("Step 3", "TF-IDF Cosine", "Weight tokens over the joint corpus; compute cosine via inverted index."),
        ("Step 4", "Top-k Pruning", "Keep top-k positive-overlap neighbors per query for a sparse graph."),
    ]
    sw, gap = 2.82, 0.25
    for idx, (num, title, desc) in enumerate(steps):
        sx = 0.65 + idx * (sw + gap)
        add_rect(slide, sx, 1.44, sw, 0.032, CRIMSON if idx == 3 else RULE_DARK)
        add_text(slide, num.upper(), sx, 1.58, sw, 0.24, size=10, font=SANS, bold=True, color=CRIMSON if idx == 3 else MUTED)
        add_text(slide, title, sx, 1.84, sw, 0.36, size=17.5, font=SERIF, bold=True, color=INK)
        add_text(slide, desc, sx, 2.26, sw, 1.24, size=14, font=SANS, color=BODY, line_spacing=1.24)
        if idx < 3:
            add_chevron(slide, sx + sw + 0.06, 2.15, w=0.12, h=0.18, color=MUTED)

    add_rect(slide, 0.65, 3.68, 12.03, 0.012, RULE_LIGHT)

    add_text(slide, "Linkage, Deduplication & Sparse Execution", 0.65, 3.90, 7.25, 0.34, size=16.5, font=SERIF, bold=True, color=INK)
    add_bullets(
        slide,
        [
            ("Record linkage: ", "index one side (unilateral) or take the union of both directions (bilateral)."),
            ("Deduplication: ", "shared inverted index, discard self-pairs, and retain each canonical pair once."),
            ("Sparse dictionaries: ", "avoid dense Cartesian matrices; pure Python standard library, zero external deps."),
        ],
        x=0.65,
        y=4.34,
        w=7.25,
        h=2.34,
        size=14.5,
        space_after=12,
        line_spacing=1.24,
    )

    # Academic Equation Box (light LaTeX style instead of dark terminal box)
    fx, fy, fw, fh = 8.18, 3.90, 4.50, 2.78
    add_box(slide, fx, fy, fw, fh, fill=PANEL_BG, border=RULE_LIGHT, accent_color=CRIMSON, accent_side="left")
    add_text(slide, "WEIGHTING & SIMILARITY EQUATIONS", fx + 0.24, fy + 0.20, fw - 0.48, 0.26, size=10, font=SANS, bold=True, color=CRIMSON)
    add_rect(slide, fx + 0.24, fy + 0.52, fw - 0.48, 0.012, RULE_LIGHT)
    add_text(
        slide,
        "idf(t) = ln((1 + N) / (1 + df(t))) + 1",
        x=fx + 0.24,
        y=fy + 0.70,
        w=fw - 0.48,
        h=0.40,
        size=15,
        font=SERIF,
        bold=True,
        italic=True,
        color=CRIMSON,
    )
    add_text(
        slide,
        "w(d, t) = tf(d, t) * idf(t)\ncos(u, v) = (w_u . w_v) / (||w_u|| ||w_v||)",
        x=fx + 0.24,
        y=fy + 1.18,
        w=fw - 0.48,
        h=0.68,
        size=14,
        font=SERIF,
        italic=True,
        color=INK,
        line_spacing=1.35,
    )
    add_rect(slide, fx + 0.24, fy + 1.94, fw - 0.48, 0.012, RULE_LIGHT)
    add_text(
        slide,
        "Note: Candidate recall is measured separately because it upper-bounds every scheduler.",
        x=fx + 0.24,
        y=fy + 2.08,
        w=fw - 0.48,
        h=0.58,
        size=12.5,
        font=SANS,
        color=MUTED,
        line_spacing=1.22,
    )


def build_slide_06(prs) -> None:
    """Slide 6: Static Scheduling Algorithms (WANG Yashi)."""
    slide = new_slide(prs, "Static Scheduling Algorithms", "2. SCHEDULING & VERIFICATION", "WANG Yashi", 6)

    rows = [
        ["Method", "Ordering Rule", "Time Complexity"],
        ["EC", "Sort all candidate edges globally by weight; emit the budget prefix", "O(E log E)"],
        ["DFS", "Rank nodes by mean incident edge weight; exhaust each neighborhood in turn", "O(E + V log V + sum d log d)"],
        ["BFS", "Same node-mean ranking; emit one edge per node per round (round-robin)", "O(E + V log V + sum d log d)"],
        ["Hybrid", "Best edge of every node first (global weight sort), then node-mean order", "O(E log E)"],
    ]
    highlights = {
        (3, 0): (GREEN_SOFT, GREEN, True),
        (4, 0): (CRIMSON_SOFT, CRIMSON, True),
    }
    add_booktabs_table(
        slide,
        rows,
        x=0.65,
        y=1.46,
        w=12.03,
        col_widths=[1.45, 7.18, 3.40],
        header_h=0.52,
        row_h=0.68,
        size=14,
        col_aligns=[PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.CENTER],
        mono_cols=(2,),
        bold_cols=(0,),
        highlight_cells=highlights,
    )

    add_box(slide, 0.65, 5.00, 5.86, 1.66, fill=PANEL_BG, border=RULE_LIGHT, accent_color=RULE_DARK, accent_side="left")
    add_text(slide, "Neighborhood Scheduling != Graph Traversal", 0.94, 5.16, 5.35, 0.30, size=14.5, font=SERIF, bold=True, color=INK)
    add_text(
        slide,
        "BFS and DFS schedule pre-weighted candidate neighborhoods ranked by node-mean similarity - not unweighted graph search.",
        x=0.94,
        y=5.52,
        w=5.35,
        h=1.00,
        size=14,
        font=SANS,
        color=BODY,
        line_spacing=1.26,
    )

    add_box(slide, 6.82, 5.00, 5.86, 1.66, fill=CRIMSON_SOFT, border=CRIMSON_RULE, accent_color=CRIMSON, accent_side="left")
    add_text(slide, "Static Ranking - No Verification Feedback", 7.11, 5.16, 5.35, 0.30, size=14.5, font=SERIF, bold=True, color=CRIMSON)
    add_text(
        slide,
        "All four methods determine the full comparison order up front. Verification outcomes (match / non-match) never update scores.",
        x=7.11,
        y=5.52,
        w=5.35,
        h=1.00,
        size=14,
        font=SANS,
        color=BODY,
        line_spacing=1.26,
    )


def build_slide_07(prs) -> None:
    """Slide 7: Correctness & Reference Verification (WANG Yashi)."""
    slide = new_slide(prs, "Correctness & Reference Verification", "2. SCHEDULING & VERIFICATION", "WANG Yashi", 7)

    stats = [
        ("29", "Unit Tests Passing", "Hand-computed orders, budget prefixes, deterministic ties, duplicates, and sparse vs. exhaustive joins.", GREEN),
        ("40", "AUC Cases Verified (< 1e-12)", "AUC integration checked directly against the pinned pyJedAI evaluator rather than assumed from names.", INK),
        ("1,888", "Executable Audit Cases", "Strategy and budget comparisons across 100 random bipartite graphs and 3 real candidate graphs.", CRIMSON),
    ]
    cw, gap = 3.81, 0.30
    for idx, (num, label, desc, color) in enumerate(stats):
        cx = 0.65 + idx * (cw + gap)
        add_rect(slide, cx, 1.46, cw, 0.040, color)
        add_text(slide, num, cx, 1.62, cw, 0.72, size=38, font=SERIF, bold=True, color=color)
        add_text(slide, label, cx, 2.38, cw, 0.30, size=14, font=SANS, bold=True, color=INK)
        add_text(slide, desc, cx, 2.74, cw, 1.24, size=14, font=SANS, color=BODY, line_spacing=1.24)

    add_box(slide, 0.65, 4.30, 12.03, 2.36, fill=CRIMSON_SOFT, border=CRIMSON_RULE, accent_color=CRIMSON, accent_side="left", accent_w=0.07)
    add_text(slide, "Key Audit Finding: Hybrid First-Round Discrepancy", 0.96, 4.48, 7.6, 0.34, size=16.5, font=SERIF, bold=True, color=CRIMSON)
    add_text(
        slide,
        "29 unit tests passed  |  Delta verified programmatically",
        x=8.20,
        y=4.52,
        w=4.22,
        h=0.28,
        size=11,
        font=SANS,
        bold=True,
        color=GREEN,
        align=PP_ALIGN.RIGHT,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_bullets(
        slide,
        [
            ("Paper specification (Sec. 6): ", "Hybrid globally sorts each node's strongest incident edge by weight, then visits remaining edges in node-mean order."),
            ("Pinned library behavior: ", "pyJedAI emits those first-round best edges in node-mean order instead of global weight order."),
            ("Our decision: ", "we kept the paper's exact specification, measured the impact on shared inputs, and documented the divergence."),
        ],
        x=0.96,
        y=4.94,
        w=11.45,
        h=1.58,
        size=14,
        space_after=7,
        line_spacing=1.22,
        marker_color=CRIMSON,
    )


def build_slide_08(prs) -> None:
    """Slide 8: Datasets & Benchmark Preparation (LIN Zhijian)."""
    slide = new_slide(prs, "Datasets & Benchmark Preparation", "3. DATASETS & AUDIT", "LIN Zhijian", 8)

    rows = [
        ["Dataset", "Task", "Records", "True Pairs", "Relation to Paper (Table 1)"],
        ["Restaurants (D1)", "Linkage", "339 / 2,256", "89", "Exact count match"],
        ["Abt-Buy (D2)", "Linkage", "1,076 / 1,076", "1,076", "Exact count match"],
        ["Cora mirror variant", "Dedup", "1,879", "62,891", "Variant (paper: 1,878 / 62,892)"],
    ]
    highlights = {
        (1, 4): (GREEN_SOFT, GREEN, True),
        (2, 4): (GREEN_SOFT, GREEN, True),
        (3, 4): (CRIMSON_SOFT, CRIMSON, True),
    }
    add_booktabs_table(
        slide,
        rows,
        x=0.65,
        y=1.46,
        w=12.03,
        col_widths=[2.75, 1.35, 2.20, 1.75, 3.98],
        header_h=0.52,
        row_h=0.64,
        size=14,
        col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        bold_cols=(0,),
        highlight_cells=highlights,
    )

    add_text(slide, "Input Pinning & Integrity", 0.65, 4.20, 6.2, 0.34, size=16.5, font=SERIF, bold=True, color=INK)
    add_bullets(
        slide,
        [
            ("Pinned source: ", "fetched from pyJedAI commit eb446095f921af3207bbefd570cc65e818194419."),
            ("Checksum verification: ", "byte length, git blob SHA, and SHA-256 verified before conversion."),
            ("Transparent labeling: ", "Cora is labeled a mirror variant; the Table 5 replay uses the authors' three linkage datasets directly."),
        ],
        x=0.65,
        y=4.60,
        w=6.28,
        h=2.14,
        size=14,
        space_after=8,
        line_spacing=1.22,
    )

    add_box(slide, 7.26, 4.20, 5.42, 2.46, fill=PANEL_BG, border=RULE_LIGHT, accent_color=CRIMSON, accent_side="left")
    add_text(slide, "Budget Protocol (Matching Paper)", 7.54, 4.38, 4.9, 0.32, size=15.5, font=SERIF, bold=True, color=CRIMSON)
    add_box(slide, 7.54, 4.82, 4.86, 0.62, fill=WHITE, border=CRIMSON_RULE)
    add_text(
        slide,
        "B = i x |ground truth|,   i = 1, 2, ..., 10",
        x=7.62,
        y=4.86,
        w=4.70,
        h=0.54,
        size=16,
        font=SERIF,
        bold=True,
        italic=True,
        color=CRIMSON,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_text(
        slide,
        "Evaluates early discovery across 1x to 10x true-pair budgets. Recall is held constant once candidates are exhausted.",
        x=7.54,
        y=5.60,
        w=4.86,
        h=0.92,
        size=13.5,
        font=SANS,
        color=BODY,
        line_spacing=1.24,
    )


def build_slide_09(prs) -> None:
    """Slide 9: Reference Audit & Provenance (LIN Zhijian)."""
    slide = new_slide(prs, "Reference Audit & Provenance", "3. DATASETS & AUDIT", "LIN Zhijian", 9)

    add_rect(slide, 6.66, 1.50, 0.012, 4.26, RULE_LIGHT)
    add_rect(slide, 0.65, 3.62, 12.03, 0.012, RULE_LIGHT)

    quads = [
        (
            0.65, 1.54, INK, "1. Clean-Room Boundary",
            "Reference code is never copied into core modules; it executes strictly inside checksum-verified external comparison scripts.",
        ),
        (
            7.00, 1.54, GREEN, "2. Component Alignment",
            "With aligned IDs on shared scores, EC, BFS, and DFS match the full D1 and D2 reference sequences identically. Cora differs by design (neighborhood endpoints).",
        ),
        (
            0.65, 3.88, CRIMSON, "3. Two Distinct Audit Questions",
            "First audit isolates scheduling given shared local scores; the follow-up Table 5 replay lets the authors' workflow generate candidates to test published proximity.",
        ),
        (
            7.00, 3.88, INK, "4. Reproducible Acquisition",
            "Raw benchmark files stay out of version control (dataset license unresolved), while pinned scripts rebuild inputs deterministically.",
        ),
    ]
    for qx, qy, color, title, body in quads:
        add_text(slide, title, qx, qy, 5.65, 0.34, size=16.5, font=SERIF, bold=True, color=color)
        add_text(slide, body, qx, qy + 0.42, 5.65, 1.48, size=14.5, font=SANS, color=BODY, line_spacing=1.28)

    add_box(slide, 0.65, 6.08, 12.03, 0.60, fill=PANEL_BG, border=RULE_LIGHT, accent_color=RULE_DARK, accent_side="left")
    add_text(
        slide,
        "Provenance recorded per run:   input SHA-256  +  parameters  +  Python/OS environment  +  explicit timing boundaries",
        x=0.94,
        y=6.12,
        w=11.50,
        h=0.52,
        size=13,
        font=SANS,
        bold=True,
        color=INK,
        valign=MSO_ANCHOR.MIDDLE,
    )


def build_slide_10(prs) -> None:
    """Slide 10: Fixed-Baseline Results (LIN Zhijian)."""
    d1 = baseline_recall("d1_restaurants")
    d2 = baseline_recall("d2_abt_buy")
    cora = baseline_recall("cora_large_variant")

    slide = new_slide(prs, "Fixed-Baseline Results (Recall@B = |Truth|)", "4. EXPERIMENTAL RESULTS", "LIN Zhijian", 10)

    rows = [
        ["Dataset / Budget B", "EC", "BFS", "DFS", "Hybrid"],
        ["Restaurants (D1) / 89", f"{d1['EC']:.4f}", f"{d1['BFS']:.4f}", f"{d1['DFS']:.4f}", f"{d1['Hybrid']:.4f}"],
        ["Abt-Buy (D2) / 1,076", f"{d2['EC']:.4f}", f"{d2['BFS']:.4f}", f"{d2['DFS']:.4f}", f"{d2['Hybrid']:.4f}"],
        ["Cora variant / 62,891", f"{cora['EC']:.4f}", f"{cora['BFS']:.4f}", f"{cora['DFS']:.4f}", f"{cora['Hybrid']:.4f}"],
    ]
    highlights = {
        (1, 3): (CRIMSON_SOFT, CRIMSON, True),
        (2, 2): (GREEN_SOFT, GREEN, True),
        (2, 4): (GREEN_SOFT, GREEN, True),
        (2, 3): (CRIMSON_SOFT, CRIMSON, True),
    }
    add_booktabs_table(
        slide,
        rows,
        x=0.65,
        y=1.42,
        w=12.03,
        col_widths=[3.63, 2.10, 2.10, 2.10, 2.10],
        header_h=0.50,
        row_h=0.58,
        size=14,
        col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        bold_cols=(0,),
        highlight_cells=highlights,
    )

    takeaways = [
        (
            "ABT-BUY (D2)  -  84.76%",
            "Scheduling Clearly Matters",
            "BFS and Hybrid recover 84.76% of true matches at B = 1,076, far ahead of EC (63.85%) and DFS (9.94%).",
            GREEN,
        ),
        (
            "RESTAURANTS (D1)  -  100% CAND.",
            "Ordering Failure Mode",
            "Every true pair survives filtering, yet early ordering fails: 78 of the first 89 pairs have cosine > 0.999999.",
            CRIMSON,
        ),
        (
            "CORA VARIANT  -  16.09% CAP",
            "Candidate Ceiling Mode",
            "Only 16.09% of true pairs reach the scheduler; all four methods tie because discarded pairs cannot be recovered.",
            INK,
        ),
    ]
    cw, gap = 3.81, 0.30
    for idx, (tag, sub, desc, color) in enumerate(takeaways):
        cx = 0.65 + idx * (cw + gap)
        cy = 4.02
        add_rect(slide, cx, cy, cw, 0.040, color)
        add_text(slide, tag, cx, cy + 0.16, cw, 0.26, size=10.5, font=SANS, bold=True, color=color)
        add_text(slide, sub, cx, cy + 0.48, cw, 0.36, size=17, font=SERIF, bold=True, color=INK)
        add_text(slide, desc, cx, cy + 0.94, cw, 1.56, size=14, font=SANS, color=BODY, line_spacing=1.26)


def build_slide_11(prs) -> None:
    """Slide 11: Sensitivity Sweep Across 42 Settings (LI Yihui)."""
    slide = new_slide(prs, "Sensitivity Sweep Across 42 Settings", "4. EXPERIMENTAL RESULTS", "LI Yihui", 11)

    fig_x, fig_y, fig_w, fig_h = 0.65, 1.32, 12.03, 3.88
    add_rect(slide, fig_x, fig_y, fig_w, fig_h, WHITE, border_color=RULE_LIGHT, border_pt=0.75)
    iw, ih = image_size(ROOT / "results/figures/scheduling_sensitivity.png")
    scale = min((fig_w - 0.18) / iw, (fig_h - 0.16) / ih)
    pw, ph = iw * scale, ih * scale
    pic = slide.shapes.add_picture(
        str(ROOT / "results/figures/scheduling_sensitivity.png"),
        Inches(fig_x + (fig_w - pw) / 2),
        Inches(fig_y + (fig_h - ph) / 2),
        Inches(pw),
        Inches(ph),
    )
    disable_shadow(pic)

    cols = [
        ("Grid Coverage", INK, "3/5-grams x k = 1, 5, 10 x indexing direction: 18 linkage settings each (D1, D2) + 6 dedup settings (Cora)."),
        ("Candidate Leverage", CRIMSON, "Bilateral indexing lifts D2 recall 98.70% -> 99.54%. On Cora, k = 1 -> 5 -> 10 lifts recall 2.08% -> 8.94% -> 16.09%."),
        ("Reporting Discipline", GREEN, "All 42 settings are reported transparently; conditions are correlated, with no label-tuned selection claim."),
    ]
    cw, gap = 3.81, 0.30
    for idx, (label, color, body) in enumerate(cols):
        cx = 0.65 + idx * (cw + gap)
        add_rect(slide, cx, 5.40, 0.60, 0.032, color)
        add_text(slide, label, cx, 5.50, cw, 0.28, size=14, font=SERIF, bold=True, color=color)
        add_text(slide, body, cx, 5.82, cw, 1.04, size=13, font=SANS, color=BODY, line_spacing=1.22)


def build_slide_12(prs) -> None:
    """Slide 12: Table 5 Replay Across Three Datasets (LI Yihui)."""
    slide = new_slide(prs, "Table 5 Replay Across Three Datasets", "4. EXPERIMENTAL RESULTS", "LI Yihui", 12)

    summary = read_csv("results/table5_comparison/summary.csv")
    alignment = read_csv("results/table5_comparison/alignment.csv")
    labels = {"D1": "Restaurants (D1)", "D2": "Abt-Buy (D2)", "D4": "DBLP-ACM (D4)"}
    rows = [["Dataset", "Largest AUC Gap (pp)", "Budgets with Same Leaders"]]
    highlights = {}
    for idx, row in enumerate(summary, 1):
        gap = max(float(row[f"{s}_max_auc_gap_pp"]) for s in ("ec", "bfs", "dfs", "hybrid"))
        rows.append([labels[row["dataset"]], f"{gap:.2f}", f"{row['winner_matches']} / {row['budgets']}"])
        if gap > 1.0:
            highlights[(idx, 1)] = (CRIMSON_SOFT, CRIMSON, True)
        else:
            highlights[(idx, 1)] = (GREEN_SOFT, GREEN, True)
        if row["winner_matches"] == row["budgets"]:
            highlights[(idx, 2)] = (GREEN_SOFT, GREEN, True)

    shared_bfs = {r["dataset"]: r for r in alignment if r["strategy"] == "BFS"}
    abt, dblp = shared_bfs["D2"], shared_bfs["D4"]
    db_swaps = int(dblp["candidate_count"]) - int(dblp["identical_positions"])

    add_text(slide, "Four published Join configurations replayed per dataset (authors' artifact & pyJedAI AUC convention)", 0.65, 1.36, 12.03, 0.34, size=14.5, font=SANS, color=MUTED)
    add_booktabs_table(
        slide,
        rows,
        x=0.65,
        y=1.82,
        w=12.03,
        col_widths=[4.03, 3.60, 4.40],
        header_h=0.52,
        row_h=0.60,
        size=14.5,
        col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        bold_cols=(0,),
        highlight_cells=highlights,
    )

    add_box(slide, 0.65, 4.42, 5.86, 1.88, fill=GREEN_SOFT, border=GREEN_RULE, accent_color=GREEN, accent_side="left")
    add_text(slide, "BFS on Shared Candidates", 0.94, 4.58, 5.35, 0.32, size=15.5, font=SERIF, bold=True, color=GREEN)
    add_text(
        slide,
        f"Exact full-sequence match on Restaurants and all {int(abt['identical_positions']):,} Abt-Buy pairs. DBLP-ACM differs at only {db_swaps} positions with identical recall and AUC at every budget.",
        x=0.94,
        y=4.96,
        w=5.35,
        h=1.18,
        size=14,
        font=SANS,
        color=BODY,
        line_spacing=1.26,
    )

    add_box(slide, 6.82, 4.42, 5.86, 1.88, fill=CRIMSON_SOFT, border=CRIMSON_RULE, accent_color=CRIMSON, accent_side="left")
    add_text(slide, "Hybrid First Round", 7.11, 4.58, 5.35, 0.32, size=15.5, font=SERIF, bold=True, color=CRIMSON)
    add_text(
        slide,
        "Our scheduler globally sorts every node's strongest edge by weight (paper Sec. 6). The reference library visits nodes by average weight - explaining divergences even on shared inputs.",
        x=7.11,
        y=4.96,
        w=5.35,
        h=1.18,
        size=14,
        font=SANS,
        color=BODY,
        line_spacing=1.26,
    )

    add_text(
        slide,
        "Source: Maciejewski et al. (SIGMOD 2025), Table 5 & author artifact; results/table5_comparison/summary.csv and alignment.csv.",
        x=0.65,
        y=6.48,
        w=12.03,
        h=0.28,
        size=11,
        font=SANS,
        italic=True,
        color=MUTED,
    )


def build_slide_13(prs) -> None:
    """Slide 13: Runtime & Memory Profiling (SHEN Tao)."""
    slide = new_slide(prs, "Runtime & Memory Profiling", "5. RESOURCES & CONCLUSIONS", "SHEN Tao", 13)

    fig_x, fig_y, fig_w, fig_h = 0.65, 1.36, 8.10, 5.40
    add_rect(slide, fig_x, fig_y, fig_w, fig_h, WHITE, border_color=RULE_LIGHT, border_pt=0.75)
    iw, ih = image_size(ROOT / "results/figures/resource_comparison.png")
    inner_w, inner_h = fig_w - 0.24, fig_h - 0.66
    scale = min(inner_w / iw, inner_h / ih)
    pw, ph = iw * scale, ih * scale
    pic = slide.shapes.add_picture(
        str(ROOT / "results/figures/resource_comparison.png"),
        Inches(fig_x + (fig_w - pw) / 2),
        Inches(fig_y + 0.14 + (inner_h - ph) / 2),
        Inches(pw),
        Inches(ph),
    )
    disable_shadow(pic)
    add_rect(slide, fig_x + 0.18, fig_y + fig_h - 0.46, fig_w - 0.36, 0.012, RULE_LIGHT)
    add_text(
        slide,
        "Top: stage runtime in s (log scale, median & min-max)   |   Bottom: whole-worker peak RSS (MiB)",
        x=fig_x + 0.14,
        y=fig_y + fig_h - 0.40,
        w=fig_w - 0.28,
        h=0.30,
        size=10.5,
        font=SANS,
        color=MUTED,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    rx, rw = 9.05, 3.63
    items = [
        (1.40, CRIMSON, "Candidate Generation Dominates", "66 ms (D1)  |  983 ms (D2)  |  8.31 s (Cora)", "Preprocessing dominates wall time and peak memory across all three benchmarks."),
        (3.26, GREEN, "Schedulers Are Millisecond-Fast", "D1: 1.5-1.9 ms   |   D2: 5.1-8.2 ms\nCora: 13.7-23.5 ms", "Switching schedulers adds negligible overhead once candidates exist."),
        (5.16, INK, "Measurement Boundaries", "5 fresh processes / stage  (randomized)", "Output signatures verified. Stage timer excludes loading; RSS covers full worker lifetime."),
    ]
    for idx, (cy, color, label, metric, note) in enumerate(items):
        add_rect(slide, rx, cy, 0.60, 0.036, color)
        add_text(slide, label, rx, cy + 0.10, rw, 0.30, size=14.5, font=SERIF, bold=True, color=color)
        two_line = "\n" in metric
        add_text(slide, metric, rx, cy + 0.44, rw, 0.48 if two_line else 0.30, size=12, font=SANS, bold=True, color=INK, line_spacing=1.24)
        add_text(slide, note, rx, cy + (0.96 if two_line else 0.80), rw, 0.72, size=12.5, font=SANS, color=MUTED, line_spacing=1.22)
        if idx < 2:
            add_rect(slide, rx, cy + 1.68, rw, 0.012, RULE_LIGHT)


def build_slide_14(prs) -> None:
    """Slide 14: Conclusions & Key Takeaways (SHEN Tao)."""
    slide = new_slide(prs, "Conclusions & Key Takeaways", "5. RESOURCES & CONCLUSIONS", "SHEN Tao", 14)

    lessons = [
        (
            "01",
            "Separate Candidates from Scheduling",
            "Measure candidate coverage independently from ordering quality - Restaurants (poor early order) and Cora (16.09% candidate ceiling) fail in opposite ways.",
            CRIMSON,
        ),
        (
            "02",
            "Verify Rules in Code, Not Names",
            "Shared labels (AUC, Hybrid) can hide different integration or ordering rules - audit the actual implementation on shared inputs.",
            INK,
        ),
        (
            "03",
            "Engineer for Reproducibility",
            "Credible replication requires pinned hashes, deterministic tie-breaking, explicit timing/RSS boundaries, and bounded claims.",
            GREEN,
        ),
    ]
    cw, gap = 3.81, 0.30
    for idx, (num, title, body, color) in enumerate(lessons):
        cx = 0.65 + idx * (cw + gap)
        add_rect(slide, cx, 1.46, cw, 0.040, color)
        add_text(slide, num, cx, 1.60, 1.0, 0.56, size=32, font=SERIF, bold=True, color=color)
        add_text(slide, title, cx, 2.22, cw, 0.66, size=17.5, font=SERIF, bold=True, color=INK, line_spacing=1.18)
        add_text(slide, body, cx, 2.98, cw, 1.62, size=14, font=SANS, color=BODY, line_spacing=1.26)

    # Academic summary closing box (light high-contrast instead of dark terminal box)
    add_box(slide, 0.65, 4.96, 12.03, 1.72, fill=PANEL_BG, border=RULE_LIGHT, accent_color=CRIMSON, accent_side="left", accent_w=0.07)
    add_text(slide, "CLEAN-ENVIRONMENT REPRODUCTION SUMMARY", 0.98, 5.14, 7.0, 0.26, size=10.5, font=SANS, bold=True, color=CRIMSON)
    add_text(
        slide,
        "Reproduced 120 baseline rows, 1,680 sensitivity grid rows, and 75 isolated resource jobs with 0.0 error.",
        x=0.98,
        y=5.48,
        w=11.35,
        h=0.40,
        size=15.5,
        font=SANS,
        bold=True,
        color=INK,
    )
    add_rect(slide, 0.98, 6.00, 11.35, 0.012, RULE_LIGHT)
    add_text(
        slide,
        "Code, report & reproduction commands:   github.com/kelvinhh/progressive_entity_matching",
        x=0.98,
        y=6.14,
        w=8.4,
        h=0.34,
        size=12.5,
        font=SANS,
        color=BODY,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_text(
        slide,
        "Thank you  -  questions welcome",
        x=9.10,
        y=6.14,
        w=3.23,
        h=0.34,
        size=13.5,
        font=SERIF,
        bold=True,
        italic=True,
        color=CRIMSON,
        align=PP_ALIGN.RIGHT,
        valign=MSO_ANCHOR.MIDDLE,
    )


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)

    build_slide_01(prs)
    build_slide_02(prs)
    build_slide_03(prs)
    build_slide_04(prs)
    build_slide_05(prs)
    build_slide_06(prs)
    build_slide_07(prs)
    build_slide_08(prs)
    build_slide_09(prs)
    build_slide_10(prs)
    build_slide_11(prs)
    build_slide_12(prs)
    build_slide_13(prs)
    build_slide_14(prs)

    # Sync all 14 slides' speaker notes directly from presentation/script.md
    for slide_no, slide in enumerate(prs.slides, 1):
        if slide_no in SCRIPT_NOTES:
            slide.notes_slide.notes_text_frame.text = SCRIPT_NOTES[slide_no]

    prs.save(OUT)
    print(f"Saved {OUT} with {TOTAL} slides")


if __name__ == "__main__":
    main()
