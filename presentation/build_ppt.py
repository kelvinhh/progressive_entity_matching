#!/usr/bin/env python3
"""Build the DSC-5003 presentation deck with python-pptx.

Bright tech theme aligned with the technical report: crisp light blue-gray
canvas (#F6F9FC), vivid blue header/accents (#2563EB), cyan (#0891B2) and
emerald (#059669) highlights, flat border-framed cards (no drop shadows).

Typography:
  - Aptos (bundled in Microsoft PowerPoint on macOS and Windows) for titles,
    section headings, body copy, and table text.
  - Consolas (bundled in Microsoft PowerPoint on macOS and Windows) for paths,
    code formulas, Big-O complexities, numeric metrics, and page indicators.

All text uses plain ASCII punctuation so every PDF/PPTX viewer renders cleanly
without missing-glyph tofu. Measured numbers are read directly from the result
CSVs and figures are embedded from results/figures/. Speaker notes hold the
spoken guide; the full script is in presentation/script.md.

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

# Bright tech palette (consistent with report/render_pdf.swift)
BG = RGBColor(0xF6, 0xF9, 0xFC)          # canvas
CARD = RGBColor(0xFF, 0xFF, 0xFF)        # elevated card surface
ZEBRA = RGBColor(0xF1, 0xF6, 0xFC)       # subtle zebra row
BORDER = RGBColor(0xCB, 0xD5, 0xE1)      # crisp hairline card border
BORDER_BLUE = RGBColor(0xBF, 0xDB, 0xFE) # soft blue border
BLUE = RGBColor(0x25, 0x63, 0xEB)        # primary vivid blue
BLUE_DARK = RGBColor(0x1D, 0x4E, 0xD8)   # deep blue header accent
BLUE_SOFT = RGBColor(0xEF, 0xF6, 0xFF)   # soft blue tint
CYAN = RGBColor(0x08, 0x91, 0xB2)        # cyan accent
CYAN_BRIGHT = RGBColor(0x06, 0xB6, 0xD4) # bright cyan hairline
CYAN_SOFT = RGBColor(0xEC, 0xFE, 0xFF)   # soft cyan tint
GREEN = RGBColor(0x05, 0x96, 0x69)       # emerald accent
GREEN_DARK = RGBColor(0x04, 0x78, 0x57)  # dark emerald text
GREEN_SOFT = RGBColor(0xEC, 0xFD, 0xF5)  # soft emerald tint
AMBER = RGBColor(0xD9, 0x77, 0x06)       # warning/finding accent
AMBER_DARK = RGBColor(0xB4, 0x53, 0x09)  # dark amber text
AMBER_SOFT = RGBColor(0xFF, 0xFB, 0xEB)  # soft amber tint
RED = RGBColor(0xEF, 0x44, 0x44)         # traffic-light red
INK = RGBColor(0x0F, 0x17, 0x2A)         # primary heading ink
BODY = RGBColor(0x1E, 0x29, 0x3B)        # body copy ink
MUTED = RGBColor(0x47, 0x55, 0x69)       # secondary copy
DIM = RGBColor(0x64, 0x74, 0x8B)         # subtle metadata
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PALE_BLUE = RGBColor(0xDB, 0xEA, 0xFE)
CODE_BG = RGBColor(0x0F, 0x17, 0x2A)     # dark slate terminal card
CODE_TEXT = RGBColor(0xE2, 0xE8, 0xF0)   # crisp light code text
CODE_CYAN = RGBColor(0x38, 0xBD, 0xF8)   # terminal highlight cyan
CODE_GREEN = RGBColor(0x34, 0xD3, 0x99)  # terminal highlight green

# Fonts natively bundled in Microsoft PowerPoint (macOS + Windows)
SANS = "Aptos"
MONO = "Consolas"

SLIDE_W = 13.333
SLIDE_H = 7.5
TOTAL = 15

TRUTH_COUNTS = {"d1_restaurants": 89, "d2_abt_buy": 1076, "cora_large_variant": 62891}


def read_csv(name: str) -> list[dict[str, str]]:
    with (ROOT / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


BASELINE = read_csv("results/fixed_baseline_metrics.csv")
RESOURCES = read_csv("results/resource_summary.csv")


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
# Low-level XML & shape helpers (flat modern styling, zero default shadows)
# ---------------------------------------------------------------------------

def disable_shadow(shape) -> None:
    """Force flat rendering by suppressing PowerPoint's default theme shadow."""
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


def set_cell_borders(cell, color_hex="E2E8F0", width_pt=0.75) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    w_emu = str(int(width_pt * 12700))
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        for old in tc_pr.findall(qn(f"a:{edge}")):
            tc_pr.remove(old)
        ln = OxmlElement(f"a:{edge}")
        ln.set("w", w_emu)
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        solid = OxmlElement("a:solidFill")
        srgb = OxmlElement("a:srgbClr")
        srgb.set("val", color_hex)
        solid.append(srgb)
        ln.append(solid)
        tc_pr.append(ln)


def set_hanging_indent(paragraph, indent_in: float = 0.24) -> None:
    """Ensure wrapped bullet lines align cleanly with text start, not the marker."""
    p_pr = paragraph._p.get_or_add_pPr()
    emu = int(indent_in * 914400)
    p_pr.set("marL", str(emu))
    p_pr.set("indent", str(-emu))


def add_rect(
    slide, x, y, w, h, fill_color, border_color=None, border_pt=0.75, rounded=False, radius=0.05
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        try:
            shape.adjustments[0] = radius
        except Exception:
            pass
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
    else:
        shape.line.fill.background()
    disable_shadow(shape)
    return shape


def add_card(
    slide,
    x,
    y,
    w,
    h,
    fill=CARD,
    border=BORDER,
    accent_color=None,
    accent_side="top",
    accent_thickness=0.055,
    rounded=False,
):
    """Add a clean flat card with an optional crisp accent bar on top or left."""
    card = add_rect(slide, x, y, w, h, fill, border_color=border, border_pt=0.85, rounded=rounded)
    if accent_color is not None:
        if accent_side == "top":
            add_rect(slide, x, y, w, accent_thickness, accent_color)
        elif accent_side == "left":
            add_rect(slide, x, y, accent_thickness, h, accent_color)
    return card


def add_text(
    slide,
    text,
    x,
    y,
    w,
    h,
    size=14,
    font=SANS,
    bold=False,
    color=BODY,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    line_spacing=1.18,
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
    run.font.color.rgb = color
    return box


def add_rich_bullets(
    slide,
    items,
    x,
    y,
    w,
    h,
    size=14,
    space_after=10,
    line_spacing=1.22,
    marker_color=CYAN,
    text_color=BODY,
    lead_color=INK,
    marker="> ",
    indent_in=0.22,
):
    """Render structured bullets with optional bold lead-in phrases and clean hanging indents.

    Each item is either:
      - str: plain text
      - (lead, body): bold lead-in + regular body
    """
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
        mrun.font.name = MONO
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


def add_chevron(slide, cx, cy, w=0.14, h=0.22, color=CYAN):
    """Add a clean flat vector right-chevron connector between pipeline cards."""
    shape = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(cx), Inches(cy), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    disable_shadow(shape)
    return shape


def add_pill(slide, text, x, y, w, h, bg_color, text_color, size=10.5, font=MONO, bold=True):
    pill = add_rect(slide, x, y, w, h, bg_color, rounded=True, radius=0.35)
    frame = pill.text_frame
    frame.word_wrap = False
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.margin_left = Pt(6)
    frame.margin_right = Pt(6)
    frame.margin_top = Pt(1)
    frame.margin_bottom = Pt(1)
    p = frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.name = font
    run.font.bold = bold
    run.font.color.rgb = text_color
    return pill


def add_picture_in_card(slide, path: Path, x, y, w, h, pad=0.10):
    """Place an image inside a crisp white bordered card, preserving aspect ratio."""
    add_card(slide, x, y, w, h, fill=CARD, border=BORDER)
    iw, ih = image_size(path)
    inner_w = w - 2 * pad
    inner_h = h - 2 * pad
    scale = min(inner_w / iw, inner_h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (w - pw) / 2
    py = y + (h - ph) / 2
    pic = slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))
    disable_shadow(pic)
    return px, py, pw, ph


def add_styled_table(
    slide,
    rows,
    x,
    y,
    w,
    col_widths,
    row_h=0.50,
    header_h=0.48,
    size=13,
    col_aligns=None,
    mono_cols=(),
    bold_cols=(),
    highlight_cells=None,
):
    """Build a crisp, vertically centered table with subtle gridlines."""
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
            set_cell_margins(cell, left=10, right=10, top=5, bottom=5)
            set_cell_borders(cell, "DCE6F2" if i > 0 else "1D4ED8", width_pt=0.75)

            p = cell.text_frame.paragraphs[0]
            p.line_spacing = 1.08
            if col_aligns and j < len(col_aligns):
                p.alignment = col_aligns[j]
            else:
                p.alignment = PP_ALIGN.CENTER

            run = p.add_run()
            run.text = str(val)
            if i == 0:
                run.font.size = Pt(size)
                run.font.name = SANS
                run.font.bold = True
                run.font.color.rgb = WHITE
                cell.fill.solid()
                cell.fill.fore_color.rgb = BLUE
            else:
                is_mono = j in mono_cols
                run.font.size = Pt(size - 0.5 if is_mono else size)
                run.font.name = MONO if is_mono else SANS
                run.font.bold = (j in bold_cols)
                run.font.color.rgb = INK if j in bold_cols else BODY
                cell.fill.solid()
                cell.fill.fore_color.rgb = ZEBRA if i % 2 == 1 else CARD

                if (i, j) in highlight_cells:
                    bg_rgb, fg_rgb, is_bold = highlight_cells[(i, j)]
                    cell.fill.fore_color.rgb = bg_rgb
                    run.font.color.rgb = fg_rgb
                    run.font.bold = is_bold
    return shape


# ---------------------------------------------------------------------------
# Slide Chrome (Header + Footer + Notes)
# ---------------------------------------------------------------------------

def add_header(slide, prs, title: str, presenter: str, path_label: str) -> None:
    bar_h = 0.86
    add_rect(slide, 0, 0, SLIDE_W, bar_h, BLUE)
    add_rect(slide, 0, bar_h, SLIDE_W, 0.04, CYAN_BRIGHT)

    # Subtle traffic-light dots (flat, cleanly centered vertically)
    dot_y = (bar_h - 0.15) / 2
    for i, color in enumerate((RED, AMBER, GREEN)):
        dot = slide.shapes.add_shape(
            MSO_SHAPE.OVAL, Inches(0.42 + 0.25 * i), Inches(dot_y), Inches(0.15), Inches(0.15)
        )
        dot.fill.solid()
        dot.fill.fore_color.rgb = color
        dot.line.fill.background()
        disable_shadow(dot)

    # Main human-readable slide title (vertically centered in the header bar)
    add_text(
        slide,
        title,
        x=1.32,
        y=0.06,
        w=7.6,
        h=bar_h - 0.12,
        size=21,
        font=SANS,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.LEFT,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # Right metadata stack: path + presenter
    if presenter:
        add_text(
            slide,
            path_label,
            x=8.75,
            y=0.14,
            w=4.18,
            h=0.28,
            size=9.5,
            font=MONO,
            color=PALE_BLUE,
            align=PP_ALIGN.RIGHT,
            valign=MSO_ANCHOR.MIDDLE,
        )
        add_text(
            slide,
            f"presenter: {presenter}",
            x=8.75,
            y=0.44,
            w=4.18,
            h=0.28,
            size=10.5,
            font=MONO,
            bold=True,
            color=WHITE,
            align=PP_ALIGN.RIGHT,
            valign=MSO_ANCHOR.MIDDLE,
        )
    else:
        add_text(
            slide,
            path_label,
            x=8.75,
            y=0.10,
            w=4.18,
            h=bar_h - 0.20,
            size=10.5,
            font=MONO,
            color=PALE_BLUE,
            align=PP_ALIGN.RIGHT,
            valign=MSO_ANCHOR.MIDDLE,
        )


def add_footer(slide, page_no: int, total: int = TOTAL, left_label: str = "~/dsc5003/group-project") -> None:
    add_rect(slide, 0.55, 7.00, SLIDE_W - 1.10, 0.012, BORDER)
    add_text(
        slide,
        left_label,
        x=0.55,
        y=7.07,
        w=8.5,
        h=0.30,
        size=9.5,
        font=MONO,
        color=DIM,
        align=PP_ALIGN.LEFT,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_text(
        slide,
        f"{page_no:02d} / {total:02d}",
        x=11.30,
        y=7.07,
        w=1.48,
        h=0.30,
        size=10,
        font=MONO,
        bold=True,
        color=CYAN,
        align=PP_ALIGN.RIGHT,
        valign=MSO_ANCHOR.MIDDLE,
    )


def new_slide(prs, title: str, presenter: str, path_label: str, page_no: int):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = BG
    add_header(slide, prs, title, presenter, path_label)
    add_footer(slide, page_no, TOTAL)
    return slide


def load_script_notes() -> dict[int, str]:
    """Parse per-slide timestamps and spoken lines from presentation/script.md."""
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
        for line in section.splitlines()[1:]:
            if line.startswith("> "):
                spoken_lines.append(line[2:].strip())
            elif line.startswith("▶ "):
                spoken_lines.append("\nHandover: " + line[2:].strip())
        notes[slide_no] = f"[{title_and_time}]\n" + " ".join(
            l for l in spoken_lines if not l.startswith("\nHandover:")
        ) + "".join(l for l in spoken_lines if l.startswith("\nHandover:"))
    return notes


SCRIPT_NOTES = load_script_notes()


def add_notes(slide, text: str, slide_no: int | None = None) -> None:
    if slide_no is not None and slide_no in SCRIPT_NOTES:
        slide.notes_slide.notes_text_frame.text = SCRIPT_NOTES[slide_no]
    else:
        slide.notes_slide.notes_text_frame.text = text


# ---------------------------------------------------------------------------
# Individual Slides
# ---------------------------------------------------------------------------

def build_slide_01(prs) -> None:
    """Slide 1: Cover / Title slide."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = BG

    # Top accent stripe across canvas
    add_rect(slide, 0, 0, SLIDE_W, 0.10, BLUE)
    add_rect(slide, 0, 0.10, SLIDE_W, 0.035, CYAN_BRIGHT)

    # Kicker pill
    add_pill(
        slide,
        "DSC-5003  |  TRACK 2  |  GROUP PROJECT",
        x=0.72,
        y=0.68,
        w=3.95,
        h=0.36,
        bg_color=GREEN_SOFT,
        text_color=GREEN_DARK,
        size=10.5,
        font=MONO,
        bold=True,
    )

    # Left vertical accent rule alongside hero title
    add_rect(slide, 0.72, 1.24, 0.08, 2.38, BLUE)

    # Hero title & subtitle
    add_text(
        slide,
        "Progressive Entity Matching",
        x=0.98,
        y=1.18,
        w=7.65,
        h=0.80,
        size=37,
        font=SANS,
        bold=True,
        color=INK,
    )
    add_text(
        slide,
        "A Design Space Exploration - Focused Replication",
        x=0.98,
        y=2.00,
        w=7.55,
        h=0.52,
        size=20,
        font=SANS,
        bold=False,
        color=BLUE,
    )
    add_text(
        slide,
        "Maciejewski, Nikoletos, Papadakis & Velegrakis\nPACMMOD 3(1), Art. 65  |  SIGMOD 2025",
        x=0.98,
        y=2.66,
        w=7.55,
        h=0.90,
        size=12.5,
        font=MONO,
        color=MUTED,
        line_spacing=1.35,
    )

    # Right-side clean terminal summary card (replaces broken >_ watermark)
    tx, ty, tw, th = 8.92, 0.84, 3.84, 2.86
    add_card(slide, tx, ty, tw, th, fill=CODE_BG, border=BLUE_DARK)
    # Mini terminal dots inside card
    for i, col in enumerate((RED, AMBER, GREEN)):
        d = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(tx + 0.20 + 0.20 * i), Inches(ty + 0.18), Inches(0.11), Inches(0.11))
        d.fill.solid()
        d.fill.fore_color.rgb = col
        d.line.fill.background()
        disable_shadow(d)
    add_text(slide, "replication.summary", tx + 0.88, ty + 0.12, 2.7, 0.24, size=9.5, font=MONO, color=DIM, align=PP_ALIGN.RIGHT)
    add_rect(slide, tx + 0.18, ty + 0.42, tw - 0.36, 0.012, RGBColor(0x33, 0x41, 0x55))

    term_box = slide.shapes.add_textbox(Inches(tx + 0.22), Inches(ty + 0.56), Inches(tw - 0.44), Inches(2.14))
    tf = term_box.text_frame
    tf.word_wrap = True
    lines = [
        ("$ ", "status --replication", CODE_GREEN, CODE_TEXT),
        ("> ", "3 benchmarks (D1, D2, Cora)", CODE_CYAN, CODE_TEXT),
        ("> ", "4 static schedulers", CODE_CYAN, CODE_TEXT),
        ("> ", "42-setting parameter grid", CODE_CYAN, CODE_TEXT),
        ("> ", "29 tests + 1,888 audit cases", CODE_CYAN, CODE_TEXT),
        ("> ", "clean-env rerun: 0.0 diff", CODE_GREEN, CODE_GREEN),
    ]
    for idx, (prefix, txt, pcol, tcol) in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(6)
        p.line_spacing = 1.12
        r1 = p.add_run()
        r1.text = prefix
        r1.font.size = Pt(11.5)
        r1.font.name = MONO
        r1.font.bold = True
        r1.font.color.rgb = pcol
        r2 = p.add_run()
        r2.text = txt
        r2.font.size = Pt(11.5)
        r2.font.name = MONO
        r2.font.bold = (idx == 0 or idx == len(lines) - 1)
        r2.font.color.rgb = tcol

    # Team card across bottom section
    add_card(slide, 0.72, 4.10, 12.04, 2.52, fill=CARD, border=BORDER, accent_color=CYAN, accent_side="left")
    add_text(
        slide,
        "$ team --list   (Data Science)",
        x=1.02,
        y=4.28,
        w=6.0,
        h=0.34,
        size=12.5,
        font=MONO,
        bold=True,
        color=GREEN_DARK,
    )
    add_rect(slide, 1.02, 4.66, 11.46, 0.012, RGBColor(0xE2, 0xE8, 0xF0))

    # 5 member tiles in a clean 3 + 2 grid
    members = [
        ("Pan Haonian", "60029039", 0, 0),
        ("WANG Yashi", "60926887", 0, 1),
        ("LIN Zhijian", "60506371", 0, 2),
        ("Tao Shen", "60797526", 1, 0),
        ("Yihui Li", "60451042", 1, 1),
    ]
    tile_w, tile_h = 3.64, 0.74
    gap_x, gap_y = 0.26, 0.18
    for name, sid, r, c in members:
        mx = 1.02 + c * (tile_w + gap_x)
        my = 4.84 + r * (tile_h + gap_y)
        add_card(slide, mx, my, tile_w, tile_h, fill=ZEBRA, border=BORDER_BLUE)
        add_text(slide, name, mx + 0.18, my + 0.10, tile_w - 0.36, 0.30, size=14.5, font=SANS, bold=True, color=INK)
        add_text(slide, f"ID: {sid}", mx + 0.18, my + 0.40, tile_w - 0.36, 0.24, size=10.5, font=MONO, color=DIM)

    # Unified non-overlapping footer
    add_footer(
        slide,
        1,
        TOTAL,
        left_label="github.com/kelvinhh/progressive_entity_matching  |  DSC-5003",
    )
    add_notes(slide, "Title slide. Everyone is on screen. The presenter names the team and the paper.")


def build_slide_02(prs) -> None:
    """Slide 2: Presentation Roadmap / Agenda."""
    slide = new_slide(prs, "Presentation Roadmap", "Pan Haonian", "~/dsc5003/agenda.md", 2)

    agenda = [
        ["#", "Topic", "Presenter", "Slides"],
        ["01", "Background, design space & scope", "Pan Haonian", "03 - 05"],
        ["02", "Candidate generation & weighting", "Pan Haonian", "06"],
        ["03", "Static scheduling algorithms", "WANG Yashi", "07"],
        ["04", "Correctness & reference verification", "WANG Yashi", "08"],
        ["05", "Datasets, reference audit & provenance", "LIN Zhijian", "09 - 10"],
        ["06", "Results: baseline & 42-setting sweep", "Tao Shen", "11 - 12"],
        ["07", "Resources, comparison & lessons", "Yihui Li", "13 - 15"],
    ]
    highlights = {(i, 0): (ZEBRA if i % 2 == 1 else CARD, CYAN, True) for i in range(1, len(agenda))}
    add_styled_table(
        slide,
        agenda,
        x=0.65,
        y=1.22,
        w=12.03,
        col_widths=[0.90, 6.53, 3.20, 1.40],
        header_h=0.52,
        row_h=0.60,
        size=13.5,
        col_aligns=[PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.CENTER],
        mono_cols=(0, 3),
        bold_cols=(0,),
        highlight_cells=highlights,
    )

    # Bottom timing summary strip
    add_card(slide, 0.65, 6.18, 12.03, 0.56, fill=BLUE_SOFT, border=BORDER_BLUE)
    add_text(
        slide,
        "15 slides   |   5 presenters   |   7:20 total (one turn per member)   |   4 short handovers",
        x=0.85,
        y=6.22,
        w=11.63,
        h=0.48,
        size=12,
        font=MONO,
        bold=True,
        color=BLUE_DARK,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_notes(slide, "One presenter hands over to the next at each numbered point. Keep transitions short.", slide_no=2)


def build_slide_03(prs) -> None:
    """Slide 3: Background & Problem Statement (Pan Haonian)."""
    slide = new_slide(prs, "Background & Problem Statement", "Pan Haonian", "~/dsc5003/slides/03-background.md", 3)

    # Left column: 3 progressive concept cards
    cards = [
        (
            "01  ENTITY MATCHING",
            BLUE,
            "Identify records referring to the same real-world entity across datasets (products, academic papers, businesses).",
        ),
        (
            "02  QUADRATIC BOTTLENECK",
            AMBER,
            "Comparing every possible pair scales as O(n^2) and is far too expensive for real-world catalogs.",
        ),
        (
            "03  PROGRESSIVE MATCHING",
            CYAN,
            "Emit matched pairs continuously by prioritizing the most promising pairs first instead of waiting for batch completion.",
        ),
    ]
    for idx, (label, accent, body) in enumerate(cards):
        cy = 1.28 + idx * 1.82
        add_card(slide, 0.65, cy, 7.55, 1.58, fill=CARD, border=BORDER, accent_color=accent, accent_side="left")
        add_text(slide, label, 0.94, cy + 0.18, 7.0, 0.30, size=11.5, font=MONO, bold=True, color=accent)
        add_text(slide, body, 0.94, cy + 0.54, 7.0, 0.92, size=15.5, font=SANS, color=BODY, line_spacing=1.25)

    # Right column: Core Research Question focal card
    rx, ry, rw, rh = 8.48, 1.28, 4.20, 5.22
    add_card(slide, rx, ry, rw, rh, fill=BLUE_SOFT, border=BORDER_BLUE, accent_color=BLUE, accent_side="top", accent_thickness=0.08)
    add_pill(slide, "// core question", rx + 0.28, ry + 0.34, 1.85, 0.34, CARD, BLUE_DARK, size=10.5)
    add_text(
        slide,
        "How many true matches can we discover before the comparison budget runs out?",
        x=rx + 0.28,
        y=ry + 0.92,
        w=rw - 0.56,
        h=2.05,
        size=21,
        font=SANS,
        bold=True,
        color=INK,
        line_spacing=1.28,
    )
    add_rect(slide, rx + 0.28, ry + 3.22, rw - 0.56, 0.015, BORDER_BLUE)
    add_text(
        slide,
        "KEY SHIFT IN OBJECTIVE",
        x=rx + 0.28,
        y=ry + 3.44,
        w=rw - 0.56,
        h=0.28,
        size=10.5,
        font=MONO,
        bold=True,
        color=CYAN,
    )
    add_text(
        slide,
        "Progressive matching is fundamentally an ordering problem: maximize early Recall@B and fixed-budget progressive recall (PR@B).",
        x=rx + 0.28,
        y=ry + 3.78,
        w=rw - 0.56,
        h=1.20,
        size=13.5,
        font=SANS,
        color=MUTED,
        line_spacing=1.25,
    )
    add_notes(slide, "Introduce entity matching with a concrete example (two product listings). Explain that progressive matching is about ordering, not just accuracy.")


def build_slide_04(prs) -> None:
    """Slide 4: Paper Design Space (Pan Haonian)."""
    slide = new_slide(prs, "Paper Design Space (SIGMOD 2025)", "Pan Haonian", "~/dsc5003/slides/04-paper.py", 4)

    # 4-stage visual pipeline flow across the top
    stages = [
        ("01", "Filtering", "Which pairs could match?", "blocking,\nnearest-neighbor join", BLUE, True),
        ("02", "Weighting", "How similar is each pair?", "TF-IDF cosine,\nembeddings", CYAN, True),
        ("03", "Scheduling", "Which pair to compare next?", "EC, BFS, DFS,\nHybrid", GREEN, True),
        ("04", "Matching", "Are the two records the same?", "learned matcher,\nrules (oracle here)", DIM, False),
    ]
    card_w = 2.78
    gap = 0.30
    start_x = 0.65
    for idx, (num, title, question, examples, color, active) in enumerate(stages):
        cx = start_x + idx * (card_w + gap)
        cy = 1.24
        ch = 3.24
        add_card(
            slide,
            cx,
            cy,
            card_w,
            ch,
            fill=CARD if active else ZEBRA,
            border=BORDER_BLUE if active else BORDER,
            accent_color=color,
            accent_side="top",
            accent_thickness=0.07,
        )
        add_text(slide, f"STAGE {num}", cx + 0.20, cy + 0.20, card_w - 0.40, 0.24, size=10.5, font=MONO, bold=True, color=color)
        add_text(slide, title, cx + 0.20, cy + 0.46, card_w - 0.40, 0.40, size=19, font=SANS, bold=True, color=INK)
        add_rect(slide, cx + 0.20, cy + 0.94, card_w - 0.40, 0.012, RGBColor(0xE2, 0xE8, 0xF0))
        add_text(slide, "Question", cx + 0.20, cy + 1.06, card_w - 0.40, 0.24, size=10, font=MONO, bold=True, color=DIM)
        add_text(slide, question, cx + 0.20, cy + 1.32, card_w - 0.40, 0.62, size=14, font=SANS, color=BODY, line_spacing=1.20)
        add_text(slide, "Examples", cx + 0.20, cy + 2.04, card_w - 0.40, 0.24, size=10, font=MONO, bold=True, color=DIM)
        add_text(slide, examples, cx + 0.20, cy + 2.30, card_w - 0.40, 0.78, size=13, font=MONO, color=MUTED, line_spacing=1.22)

        # Clean vector chevron connector between cards
        if idx < 3:
            add_chevron(slide, cx + card_w + 0.08, cy + ch / 2 - 0.11, w=0.14, h=0.22, color=CYAN)

    # Bottom two-part contribution & replication focus card
    add_card(slide, 0.65, 4.78, 12.03, 1.92, fill=BLUE_SOFT, border=BORDER_BLUE, accent_color=BLUE, accent_side="left")
    add_text(slide, "PAPER CONTRIBUTION & OUR REPLICATION FOCUS", 0.96, 4.96, 11.4, 0.28, size=11, font=MONO, bold=True, color=BLUE_DARK)
    add_rich_bullets(
        slide,
        [
            ("Paper contribution: ", "a four-stage design-space framework + large experimental study across 18 datasets (10 record linkage + 8 deduplication)."),
            ("Our focus: ", "a controlled Join-family pipeline (Stages 01-02) paired with the four static schedulers (Stage 03) under an oracle verifier (Stage 04)."),
        ],
        x=0.94,
        y=5.32,
        w=11.45,
        h=1.26,
        size=13.5,
        space_after=8,
        line_spacing=1.20,
    )
    add_notes(slide, "Explain that the paper combines many pipeline options and evaluates them together. Our replication focuses on one Join-family pipeline and the four static schedulers.")


def build_slide_05(prs) -> None:
    """Slide 5: Replication Scope (Pan Haonian)."""
    slide = new_slide(prs, "Controlled Replication Scope", "Pan Haonian", "~/dsc5003/slides/05-scope.cfg", 5)

    # Left Card: In Scope
    add_card(slide, 0.65, 1.28, 7.15, 4.30, fill=CARD, border=BORDER, accent_color=GREEN, accent_side="top", accent_thickness=0.07)
    add_text(slide, "IN SCOPE  -  CONTROLLED SUBSET", 0.94, 1.52, 6.5, 0.32, size=12, font=MONO, bold=True, color=GREEN_DARK)
    add_rich_bullets(
        slide,
        [
            ("Single Join-family pipeline: ", "lightweight candidate generator + four static schedulers (EC, BFS, DFS, Hybrid)."),
            ("Controlled comparison: ", "all schedulers receive identical candidate sets and edge weights in every configuration."),
            ("Oracle evaluation: ", "ground-truth labels simulate a perfect verifier, matching the paper's experimental setting."),
            ("Output & metric: ", "a ranked list of candidate pairs evaluated by Recall@B across ten budgets."),
        ],
        x=0.94,
        y=1.98,
        w=6.55,
        h=3.40,
        size=15,
        space_after=14,
        line_spacing=1.24,
        marker_color=GREEN,
    )

    # Right Card: Explicitly Excluded
    add_card(slide, 8.10, 1.28, 4.58, 4.30, fill=ZEBRA, border=BORDER, accent_color=DIM, accent_side="top", accent_thickness=0.07)
    add_text(slide, "OUT OF SCOPE", 8.38, 1.52, 4.0, 0.32, size=12, font=MONO, bold=True, color=MUTED)
    excluded = [
        ("Neural embeddings", "No dense transformer encoders or GPU vector indices."),
        ("Learned verification", "No trained ML matcher; isolates scheduler ordering from classifier errors."),
        ("Full Blocking / Sorting space", "Focuses on one controlled Join-family baseline."),
        ("Streaming ingestion", "Static batch candidate graphs only."),
    ]
    for idx, (head, desc) in enumerate(excluded):
        ey = 1.94 + idx * 0.88
        add_text(slide, f"- {head}", 8.38, ey, 4.05, 0.26, size=13.5, font=SANS, bold=True, color=INK)
        add_text(slide, desc, 8.54, ey + 0.28, 3.88, 0.50, size=12, font=SANS, color=MUTED, line_spacing=1.18)

    # Bottom rationale banner
    add_card(slide, 0.65, 5.84, 12.03, 0.80, fill=BLUE_SOFT, border=BORDER_BLUE, accent_color=BLUE, accent_side="left")
    add_text(
        slide,
        "Why narrow the scope?  Holding candidates and weights fixed isolates scheduling quality from upstream pipeline changes.",
        x=0.96,
        y=5.92,
        w=11.45,
        h=0.64,
        size=13.5,
        font=SANS,
        bold=True,
        color=BLUE_DARK,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_notes(slide, "State clearly what we did and did not replicate. The controlled setting isolates ordering quality from candidate-generation changes.")


def build_slide_06(prs) -> None:
    """Slide 6: Filtering & Weighting Pipeline (Pan Haonian)."""
    slide = new_slide(prs, "Candidate Generation & Weighting", "Pan Haonian", "~/dsc5003/src/pem/candidates.py", 6)

    # Top 4-step pipeline
    steps = [
        ("STEP 1", "Normalize", "NFKC, case folding, whitespace collapse; concatenate attributes and drop IDs.", BLUE),
        ("STEP 2", "Character n-grams", "Extract character 3-grams or 5-grams over normalized record text.", CYAN),
        ("STEP 3", "TF-IDF Cosine", "Weight tokens over the joint corpus; compute cosine similarity via inverted index.", BLUE),
        ("STEP 4", "Top-k Pruning", "Keep top-k positive-overlap neighbors per query for a sparse candidate graph.", GREEN),
    ]
    sw, gap = 2.82, 0.25
    for idx, (tag, title, desc, color) in enumerate(steps):
        sx = 0.65 + idx * (sw + gap)
        add_card(slide, sx, 1.26, sw, 2.38, fill=CARD, border=BORDER, accent_color=color, accent_side="top", accent_thickness=0.065)
        add_text(slide, tag, sx + 0.18, 1.44, sw - 0.36, 0.24, size=10, font=MONO, bold=True, color=color)
        add_text(slide, title, sx + 0.18, 1.70, sw - 0.36, 0.36, size=16, font=SANS, bold=True, color=INK)
        add_text(slide, desc, sx + 0.18, 2.12, sw - 0.36, 1.38, size=13.5, font=SANS, color=BODY, line_spacing=1.22)
        if idx < 3:
            add_chevron(slide, sx + sw + 0.06, 1.26 + 2.38 / 2 - 0.11, w=0.13, h=0.22, color=CYAN)

    # Bottom left: Implementation details card
    add_card(slide, 0.65, 3.92, 7.25, 2.74, fill=CARD, border=BORDER, accent_color=CYAN, accent_side="left")
    add_text(slide, "LINKAGE, DEDUPLICATION & SPARSE STORAGE", 0.94, 4.10, 6.7, 0.28, size=11, font=MONO, bold=True, color=CYAN)
    add_rich_bullets(
        slide,
        [
            ("Record linkage: ", "index one side (unilateral) or both sides (bilateral) and canonicalize emitted pairs."),
            ("Deduplication: ", "use a shared inverted index, discard self-pairs, and canonicalize (min_id, max_id)."),
            ("Sparse dictionaries: ", "avoid dense Cartesian matrices; work scales with postings visited, pure Python stdlib."),
        ],
        x=0.94,
        y=4.48,
        w=6.68,
        h=2.05,
        size=14,
        space_after=11,
        line_spacing=1.22,
    )

    # Bottom right: Clean dark code / formula card
    fx, fy, fw, fh = 8.18, 3.92, 4.50, 2.74
    add_card(slide, fx, fy, fw, fh, fill=CODE_BG, border=BLUE_DARK)
    add_text(slide, "// weighting formulas", fx + 0.24, fy + 0.20, fw - 0.48, 0.28, size=11, font=MONO, bold=True, color=CODE_GREEN)
    add_rect(slide, fx + 0.24, fy + 0.54, fw - 0.48, 0.012, RGBColor(0x33, 0x41, 0x55))
    add_text(
        slide,
        "idf(t) = ln((1 + N) / (1 + df(t))) + 1",
        x=fx + 0.24,
        y=fy + 0.72,
        w=fw - 0.48,
        h=0.38,
        size=12,
        font=MONO,
        bold=True,
        color=CODE_CYAN,
    )
    add_text(
        slide,
        "w(d, t) = tf(d, t) * idf(t)\ncos(u, v) = dot(w_u, w_v) / (||w_u|| * ||w_v||)",
        x=fx + 0.24,
        y=fy + 1.18,
        w=fw - 0.48,
        h=0.62,
        size=10.5,
        font=MONO,
        color=CODE_TEXT,
        line_spacing=1.40,
    )
    add_rect(slide, fx + 0.24, fy + 1.88, fw - 0.48, 0.012, RGBColor(0x33, 0x41, 0x55))
    add_text(
        slide,
        "Note: candidate recall is measured separately because it upper-bounds all schedulers.",
        x=fx + 0.24,
        y=fy + 2.02,
        w=fw - 0.48,
        h=0.58,
        size=11.5,
        font=SANS,
        color=RGBColor(0x94, 0xA3, 0xB8),
        line_spacing=1.22,
    )
    add_notes(slide, "Walk through one formula on the whiteboard if time permits: idf and cosine. Mention that candidate recall is measured separately because it caps everything else.")


def build_slide_07(prs) -> None:
    """Slide 7: Static Scheduling Algorithms (WANG Yashi)."""
    slide = new_slide(prs, "Static Scheduling Algorithms", "WANG Yashi", "~/dsc5003/src/pem/scheduling.py", 7)

    rows = [
        ["Method", "Ordering Rule", "Time Complexity"],
        ["EC", "Sort all candidate edges globally by weight; emit the budget prefix", "O(E log E)"],
        ["DFS", "Rank nodes by mean incident edge weight; exhaust each neighborhood in turn", "O(E + V log V + sum d log d)"],
        ["BFS", "Same node-mean ranking; emit one edge per node per round (round-robin)", "O(E + V log V + sum d log d)"],
        ["Hybrid", "Best edge of every node first (global weight sort), then node-mean order", "O(E log E)"],
    ]
    highlights = {
        (1, 0): (BLUE_SOFT, BLUE_DARK, True),
        (2, 0): (AMBER_SOFT, AMBER_DARK, True),
        (3, 0): (CYAN_SOFT, CYAN, True),
        (4, 0): (GREEN_SOFT, GREEN_DARK, True),
    }
    add_styled_table(
        slide,
        rows,
        x=0.65,
        y=1.28,
        w=12.03,
        col_widths=[1.45, 7.18, 3.40],
        header_h=0.52,
        row_h=0.68,
        size=13.5,
        col_aligns=[PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.CENTER],
        mono_cols=(0, 2),
        bold_cols=(0,),
        highlight_cells=highlights,
    )

    # Bottom 2 conceptual clarification cards (eliminates blank lower half)
    add_card(slide, 0.65, 4.86, 5.86, 1.78, fill=CARD, border=BORDER, accent_color=CYAN, accent_side="left")
    add_text(slide, "NEIGHBORHOOD SCHEDULING != GRAPH TRAVERSAL", 0.94, 5.04, 5.35, 0.28, size=11, font=MONO, bold=True, color=CYAN)
    add_text(
        slide,
        "BFS and DFS here schedule pre-weighted candidate neighborhoods ranked by node-mean similarity - they do not perform standard unweighted graph search.",
        x=0.94,
        y=5.40,
        w=5.35,
        h=1.10,
        size=14,
        font=SANS,
        color=BODY,
        line_spacing=1.24,
    )

    add_card(slide, 6.82, 4.86, 5.86, 1.78, fill=BLUE_SOFT, border=BORDER_BLUE, accent_color=BLUE, accent_side="left")
    add_text(slide, "// STATIC RANKING - NO VERIFICATION FEEDBACK", 7.11, 5.04, 5.35, 0.28, size=11, font=MONO, bold=True, color=BLUE_DARK)
    add_text(
        slide,
        "All four methods produce a fixed comparison order up front. Verification outcomes (match / non-match) never dynamically re-score remaining pairs.",
        x=7.11,
        y=5.40,
        w=5.35,
        h=1.10,
        size=14,
        font=SANS,
        color=BODY,
        line_spacing=1.24,
    )
    add_notes(slide, "Emphasize: BFS/DFS here schedule candidate neighborhoods, they are not graph traversal. Ranking is static; verification outcomes do not update it.")


def build_slide_08(prs) -> None:
    """Slide 8: Correctness & Verification (WANG Yashi)."""
    slide = new_slide(prs, "Correctness & Reference Verification", "WANG Yashi", "~/dsc5003/tests", 8)

    # Top row: 3 KPI Stat Cards
    stats = [
        ("29", "UNIT TESTS PASSING", "Hand-computed orders, budget prefixes, tie handling, duplicate removal, and sparse vs. exhaustive join.", GREEN),
        ("40", "AUC CASES @ 1e-12", "AUC integration verified directly against the actual pinned pyJedAI implementation (not assumed from names).", BLUE),
        ("1,888", "AUDIT CASES EXECUTED", "Executable strategy/budget comparisons across 100 synthetic random graphs + 3 real candidate graphs.", CYAN),
    ]
    cw, gap = 3.81, 0.30
    for idx, (num, label, desc, color) in enumerate(stats):
        cx = 0.65 + idx * (cw + gap)
        add_card(slide, cx, 1.28, cw, 2.84, fill=CARD, border=BORDER, accent_color=color, accent_side="top", accent_thickness=0.07)
        add_text(slide, num, cx + 0.24, 1.52, cw - 0.48, 0.72, size=36, font=MONO, bold=True, color=color)
        add_text(slide, label, cx + 0.24, 2.28, cw - 0.48, 0.30, size=11, font=MONO, bold=True, color=INK)
        add_rect(slide, cx + 0.24, 2.62, cw - 0.48, 0.012, RGBColor(0xE2, 0xE8, 0xF0))
        add_text(slide, desc, cx + 0.24, 2.74, cw - 0.48, 1.24, size=13.5, font=SANS, color=BODY, line_spacing=1.22)

    # Bottom full-width highlighted audit finding card
    add_card(slide, 0.65, 4.42, 12.03, 2.22, fill=AMBER_SOFT, border=RGBColor(0xFC, 0xD3, 0x4D), accent_color=AMBER, accent_side="left", accent_thickness=0.08)
    add_pill(slide, "REAL DISCREPANCY FOUND", 0.96, 4.64, 2.55, 0.34, AMBER, WHITE, size=10.5)
    add_text(
        slide,
        "// OK - 29 passed  |  Hybrid specification divergence documented",
        x=6.80,
        y=4.64,
        w=5.62,
        h=0.34,
        size=10.5,
        font=MONO,
        bold=True,
        color=GREEN_DARK,
        align=PP_ALIGN.RIGHT,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_rich_bullets(
        slide,
        [
            ("Paper specification: ", "Hybrid emits each node's best incident edge in global descending weight order, then continues in node-mean order."),
            ("Pinned library behavior: ", "pyJedAI emits those first best edges in node-mean order instead of global weight order."),
            ("Our decision: ", "we kept the paper's exact specification, verified the delta programmatically, and documented the discrepancy transparently."),
        ],
        x=0.96,
        y=5.10,
        w=11.45,
        h=1.42,
        size=13.5,
        space_after=6,
        line_spacing=1.18,
        marker_color=AMBER_DARK,
    )
    add_notes(slide, "The Hybrid discrepancy is a strong point: we did not silently pick whichever variant looked better. Metric conventions were checked in code, not assumed from names.")


def build_slide_09(prs) -> None:
    """Slide 9: Datasets & Benchmark Preparation (LIN Zhijian)."""
    slide = new_slide(prs, "Datasets & Benchmark Preparation", "LIN Zhijian", "~/dsc5003/configs/benchmarks", 9)

    rows = [
        ["Dataset", "Task", "Records", "True Pairs", "Relation to Paper (Table 1)"],
        ["Restaurants (D1)", "Linkage", "339 / 2,256", "89", "Exact count match"],
        ["Abt-Buy (D2)", "Linkage", "1,076 / 1,076", "1,076", "Exact count match"],
        ["Cora mirror variant", "Dedup", "1,879", "62,891", "Variant (paper: 1,878 / 62,892)"],
    ]
    highlights = {
        (1, 4): (GREEN_SOFT, GREEN_DARK, True),
        (2, 4): (GREEN_SOFT, GREEN_DARK, True),
        (3, 4): (AMBER_SOFT, AMBER_DARK, True),
    }
    add_styled_table(
        slide,
        rows,
        x=0.65,
        y=1.28,
        w=12.03,
        col_widths=[2.75, 1.35, 2.20, 1.75, 3.98],
        header_h=0.52,
        row_h=0.66,
        size=13.5,
        col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        mono_cols=(2, 3),
        bold_cols=(0,),
        highlight_cells=highlights,
    )

    # Bottom 2 cards: Input Pinning & Evaluation Budget Protocol
    add_card(slide, 0.65, 4.02, 6.28, 2.66, fill=CARD, border=BORDER, accent_color=BLUE, accent_side="left")
    add_text(slide, "INPUT PINNING & INTEGRITY", 0.94, 4.20, 5.7, 0.28, size=11, font=MONO, bold=True, color=BLUE)
    add_rich_bullets(
        slide,
        [
            ("Pinned commit: ", "datasets fetched from pyJedAI commit eb446095f921af3207bbefd570cc65e818194419."),
            ("Checksum verified: ", "file byte length, git blob SHA, and SHA-256 verified before conversion."),
            ("Honest labeling: ", "Cora is tagged as a mirror variant rather than claiming identity with Table 1."),
        ],
        x=0.94,
        y=4.56,
        w=5.75,
        h=1.96,
        size=13.5,
        space_after=7,
        line_spacing=1.18,
    )

    add_card(slide, 7.20, 4.02, 5.48, 2.66, fill=BLUE_SOFT, border=BORDER_BLUE, accent_color=CYAN, accent_side="left")
    add_text(slide, "BUDGET PROTOCOL (MATCHING PAPER)", 7.48, 4.20, 4.9, 0.28, size=11, font=MONO, bold=True, color=CYAN)
    add_card(slide, 7.48, 4.62, 4.92, 0.68, fill=CARD, border=BORDER_BLUE)
    add_text(
        slide,
        "B = i x |ground truth|   for i = 1..10",
        x=7.58,
        y=4.68,
        w=4.72,
        h=0.56,
        size=14,
        font=MONO,
        bold=True,
        color=BLUE_DARK,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_text(
        slide,
        "Evaluates early discovery across 1x to 10x true-pair budgets. Recall is held constant once all generated candidates are exhausted.",
        x=7.48,
        y=5.48,
        w=4.92,
        h=1.00,
        size=13.5,
        font=SANS,
        color=BODY,
        line_spacing=1.24,
    )
    add_notes(slide, "Explain that Cora differs from the paper's copy (1,879 records / 62,891 pairs vs 1,878 / 62,892), so we label it a mirror variant instead of pretending it matches.")


def build_slide_10(prs) -> None:
    """Slide 10: Reference Audit & Provenance (LIN Zhijian)."""
    slide = new_slide(prs, "Reference Audit & Provenance", "LIN Zhijian", "~/dsc5003/scripts/audit_reference.py", 10)

    # 2x2 structured card grid
    quads = [
        (
            0.65, 1.28, BLUE, "01  CLEAN-ROOM BOUNDARY",
            "Reference implementation is never copied into core source code; it is invoked strictly inside checksum-verified external comparison scripts.",
        ),
        (
            6.82, 1.28, GREEN, "02  COMPONENT ALIGNMENT",
            "With aligned ID ordering, EC, BFS, and DFS reproduce the full D1 and D2 sequences identically. Cora differs by design (neighborhood endpoint convention).",
        ),
        (
            0.65, 3.74, AMBER, "03  DOCUMENTED DEVIATIONS",
            "Every divergence from reference code is explicitly logged: vectorizer path, top-k tie handling, and string vs. numeric ID sorting.",
        ),
        (
            6.82, 3.74, CYAN, "04  REPRODUCIBLE ACQUISITION",
            "Raw benchmark files stay out of version control (dataset license unresolved), while the pinned acquisition script rebuilds them deterministically.",
        ),
    ]
    for qx, qy, color, title, body in quads:
        add_card(slide, qx, qy, 5.86, 2.20, fill=CARD, border=BORDER, accent_color=color, accent_side="top", accent_thickness=0.065)
        add_text(slide, title, qx + 0.24, qy + 0.24, 5.38, 0.30, size=11.5, font=MONO, bold=True, color=color)
        add_text(slide, body, qx + 0.24, qy + 0.64, 5.38, 1.38, size=14.5, font=SANS, color=BODY, line_spacing=1.26)

    # Bottom provenance bar
    add_card(slide, 0.65, 6.16, 12.03, 0.54, fill=CODE_BG, border=BLUE_DARK)
    add_text(
        slide,
        "// provenance recorded per run: input SHA-256 + parameters + Python/OS env + timing boundaries",
        x=0.88,
        y=6.20,
        w=11.58,
        h=0.46,
        size=11.5,
        font=MONO,
        bold=True,
        color=CODE_GREEN,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_notes(slide, "Provenance is a selling point: every experiment records input hashes, parameters, environment, and timing boundaries.")


def build_slide_11(prs) -> None:
    """Slide 11: Fixed-Baseline Results (Tao Shen)."""
    d1 = baseline_recall("d1_restaurants")
    d2 = baseline_recall("d2_abt_buy")
    cora = baseline_recall("cora_large_variant")

    slide = new_slide(prs, "Fixed-Baseline Results (Recall@B = |Truth|)", "Tao Shen", "~/dsc5003/results/fixed_baseline_metrics.csv", 11)

    rows = [
        ["Dataset / Budget B", "EC", "BFS", "DFS", "Hybrid"],
        ["Restaurants (D1) / 89", f"{d1['EC']:.4f}", f"{d1['BFS']:.4f}", f"{d1['DFS']:.4f}", f"{d1['Hybrid']:.4f}"],
        ["Abt-Buy (D2) / 1,076", f"{d2['EC']:.4f}", f"{d2['BFS']:.4f}", f"{d2['DFS']:.4f}", f"{d2['Hybrid']:.4f}"],
        ["Cora variant / 62,891", f"{cora['EC']:.4f}", f"{cora['BFS']:.4f}", f"{cora['DFS']:.4f}", f"{cora['Hybrid']:.4f}"],
    ]
    highlights = {
        (1, 4): (BLUE_SOFT, BLUE_DARK, True),
        (2, 2): (GREEN_SOFT, GREEN_DARK, True),
        (2, 4): (GREEN_SOFT, GREEN_DARK, True),
        (2, 3): (AMBER_SOFT, AMBER_DARK, True),
        (1, 3): (AMBER_SOFT, AMBER_DARK, True),
    }
    add_styled_table(
        slide,
        rows,
        x=0.65,
        y=1.24,
        w=12.03,
        col_widths=[3.63, 2.10, 2.10, 2.10, 2.10],
        header_h=0.50,
        row_h=0.60,
        size=13.5,
        col_aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        mono_cols=(1, 2, 3, 4),
        bold_cols=(0,),
        highlight_cells=highlights,
    )

    # Bottom 3 diagnostic takeaway cards (one per dataset)
    takeaways = [
        (
            "ABT-BUY (D2)",
            "Scheduling Clearly Matters",
            "84.76%",
            "BFS and Hybrid find 84.76% of all matches at B = 1,076, outperforming EC (63.85%) and DFS (9.94%) by a wide margin.",
            GREEN,
        ),
        (
            "RESTAURANTS (D1)",
            "Ordering Failure Mode",
            "100% cand.",
            "Candidate recall is 100%, yet early recall is poor: 78 of the first 89 pairs have cosine > 0.999999 - similarity != identity.",
            AMBER,
        ),
        (
            "CORA VARIANT",
            "Candidate Ceiling Mode",
            "16.09% cap",
            "Only 16.09% of true pairs survive candidate generation; all four schedulers tie at the cap because discarded pairs cannot be recovered.",
            BLUE,
        ),
    ]
    cw, gap = 3.81, 0.30
    for idx, (ds, sub, kpi, desc, color) in enumerate(takeaways):
        cx = 0.65 + idx * (cw + gap)
        cy = 3.86
        add_card(slide, cx, cy, cw, 2.82, fill=CARD, border=BORDER, accent_color=color, accent_side="top", accent_thickness=0.07)
        add_text(slide, ds, cx + 0.22, cy + 0.20, 2.05, 0.26, size=10.5, font=MONO, bold=True, color=color)
        add_pill(slide, kpi, cx + cw - 1.38, cy + 0.16, 1.18, 0.32, ZEBRA, color, size=10)
        add_text(slide, sub, cx + 0.22, cy + 0.56, cw - 0.44, 0.36, size=16, font=SANS, bold=True, color=INK)
        add_text(slide, desc, cx + 0.22, cy + 1.02, cw - 0.44, 1.66, size=13.5, font=SANS, color=BODY, line_spacing=1.24)
    add_notes(slide, "Lead with Abt-Buy: it shows the scheduling effect. Then explain the two failure modes: bad ordering (D1) vs bad candidates (Cora).")


def build_slide_12(prs) -> None:
    """Slide 12: 42-Setting Sensitivity Sweep (Tao Shen) - Full-width top figure + 3 bottom takeaway cards."""
    slide = new_slide(prs, "Sensitivity Sweep Across 42 Settings", "Tao Shen", "~/dsc5003/results/sweep_metrics.csv", 12)

    # Wide panoramic figure (aspect ratio 3.02:1) gets full width on top!
    add_picture_in_card(
        slide,
        ROOT / "results/figures/scheduling_sensitivity.png",
        x=0.55,
        y=1.10,
        w=12.23,
        h=4.06,
        pad=0.08,
    )

    # Bottom 3 compact structured takeaway cards
    cards = [
        (
            "GRID COVERAGE",
            BLUE,
            "3/5-grams x k=1/5/10 x indexing direction: 18 linkage settings each (D1, D2) + 6 dedup settings (Cora).",
        ),
        (
            "CANDIDATE LEVERAGE",
            GREEN,
            "Bilateral indexing lifts D2 candidate recall 98.70% -> 99.54%. On Cora, k=1->5->10 raises recall 2.08% -> 8.94% -> 16.09%; 5-grams do not lift the cap.",
        ),
        (
            "REPORTING DISCIPLINE",
            CYAN,
            "Every setting is reported transparently; conditions are correlated, and no label-tuned setting is claimed as independently validated.",
        ),
    ]
    cw, gap = 3.91, 0.25
    for idx, (label, color, body) in enumerate(cards):
        cx = 0.55 + idx * (cw + gap)
        add_card(slide, cx, 5.30, cw, 1.54, fill=CARD, border=BORDER, accent_color=color, accent_side="left", accent_thickness=0.06)
        add_text(slide, label, cx + 0.20, 5.42, cw - 0.34, 0.24, size=10, font=MONO, bold=True, color=color)
        add_text(slide, body, cx + 0.20, 5.69, cw - 0.34, 1.06, size=12, font=SANS, color=BODY, line_spacing=1.18)
    add_notes(slide, "Each dot is one setting's mean fixed-budget PR across ten budgets. Stress that settings are correlated conditions, not independent repeats.")


def build_slide_13(prs) -> None:
    """Slide 13: Resource Profiling (Yihui Li) - Large left figure + structured right metric cards."""
    slide = new_slide(prs, "Runtime & Memory Profiling", "Yihui Li", "~/dsc5003/results/resource_summary.csv", 13)

    # Left: crisp figure card (aspect ratio 1.94:1) with subtle bottom caption bar
    fig_x, fig_y, fig_w, fig_h = 0.55, 1.22, 8.20, 5.52
    add_card(slide, fig_x, fig_y, fig_w, fig_h, fill=CARD, border=BORDER)
    iw, ih = image_size(ROOT / "results/figures/resource_comparison.png")
    inner_w, inner_h = fig_w - 0.24, fig_h - 0.72
    scale = min(inner_w / iw, inner_h / ih)
    pw, ph = iw * scale, ih * scale
    px = fig_x + (fig_w - pw) / 2
    py = fig_y + 0.16 + (inner_h - ph) / 2
    pic = slide.shapes.add_picture(
        str(ROOT / "results/figures/resource_comparison.png"),
        Inches(px), Inches(py), Inches(pw), Inches(ph),
    )
    disable_shadow(pic)
    add_rect(slide, fig_x + 0.18, fig_y + fig_h - 0.50, fig_w - 0.36, 0.012, RGBColor(0xE2, 0xE8, 0xF0))
    add_text(
        slide,
        "Top: stage runtime in s (log scale, median & min-max)  |  Bottom: whole-worker peak RSS (MiB)",
        x=fig_x + 0.16,
        y=fig_y + fig_h - 0.42,
        w=fig_w - 0.32,
        h=0.32,
        size=9.5,
        font=MONO,
        color=DIM,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    # Right: 3 stacked metric & methodology cards
    rx, rw = 8.95, 3.83
    right_cards = [
        (
            1.22, 1.72, BLUE, "CANDIDATE GENERATION DOMINATES",
            "66 ms (D1) | 983 ms (D2) | 8.31 s (Cora)",
            "Preprocessing dominates end-to-end wall time and peak memory across all three benchmarks.",
        ),
        (
            3.12, 1.72, GREEN, "SCHEDULERS ARE MILLISECOND-FAST",
            "D1: 1.5-1.9 ms  |  D2: 5.1-8.2 ms\nCora: 13.7-23.5 ms",
            "Switching schedulers adds negligible overhead while substantially improving early recall.",
        ),
        (
            5.02, 1.72, CYAN, "MEASUREMENT PROTOCOL & BOUNDARIES",
            "5 fresh processes/stage | randomized order",
            "Output signatures verified. Stage timer excludes loading/startup; RSS covers full worker lifetime.",
        ),
    ]
    for cy, ch, color, label, metric, note in right_cards:
        add_card(slide, rx, cy, rw, ch, fill=CARD, border=BORDER, accent_color=color, accent_side="left", accent_thickness=0.06)
        add_text(slide, label, rx + 0.18, cy + 0.14, rw - 0.30, 0.24, size=9.8, font=MONO, bold=True, color=color)
        is_two_line = "\n" in metric
        add_text(
            slide,
            metric,
            rx + 0.18,
            cy + 0.42,
            rw - 0.30,
            0.46 if is_two_line else 0.32,
            size=10.5,
            font=MONO,
            bold=True,
            color=INK,
            line_spacing=1.22,
        )
        add_text(
            slide,
            note,
            rx + 0.18,
            cy + (0.94 if is_two_line else 0.80),
            rw - 0.30,
            0.70,
            size=12,
            font=SANS,
            color=MUTED,
            line_spacing=1.20,
        )
    add_notes(slide, "Point out that even though schedulers are fast, total preprocessing still matters, and changing the scheduler can change early recall substantially.")


def build_slide_14(prs) -> None:
    """Slide 14: Comparison with Paper & Limitations (Yihui Li)."""
    slide = new_slide(prs, "Comparison with Paper & Limitations", "Yihui Li", "~/dsc5003/slides/14-comparison.md", 14)

    # Left card: Comparison & 7 causes of divergence
    add_card(slide, 0.65, 1.28, 6.75, 5.36, fill=CARD, border=BORDER, accent_color=BLUE, accent_side="top", accent_thickness=0.07)
    add_text(slide, "COMPARISON WITH PAPER SEC. 7.3", 0.94, 1.50, 6.15, 0.30, size=11.5, font=MONO, bold=True, color=BLUE)
    add_rich_bullets(
        slide,
        [
            ("Compatible behavior: ", "strong Join-family BFS on Abt-Buy (D2); different best ordering on Restaurants (D1), where the paper tunes per scheduler."),
            ("No exact-number claim: ", "qualitative trends align, but exact numerical reproduction is intentionally not claimed."),
        ],
        x=0.94,
        y=1.92,
        w=6.18,
        h=1.78,
        size=14.5,
        space_after=12,
        line_spacing=1.24,
    )
    add_rect(slide, 0.94, 3.84, 6.18, 0.012, RGBColor(0xE2, 0xE8, 0xF0))
    add_text(slide, "WHY EXACT NUMBERS DIFFER (7 FACTORS)", 0.94, 4.02, 6.15, 0.28, size=10.5, font=MONO, bold=True, color=CYAN)

    factors = [
        "Input dataset versions",
        "IDF smoothing formula",
        "Similarity function",
        "Tie-breaking rules",
        "Hybrid specification",
        "AUC integration rule",
        "Dependency revision",
    ]
    # Render as neat 2-column tag list inside left card
    for idx, fac in enumerate(factors):
        col = idx % 2
        row = idx // 2
        fx = 0.94 + col * 3.12
        fy = 4.42 + row * 0.50
        add_card(slide, fx, fy, 2.94, 0.38, fill=ZEBRA, border=BORDER_BLUE)
        add_text(slide, f"> {fac}", fx + 0.12, fy + 0.04, 2.72, 0.30, size=11.5, font=MONO, color=BODY, valign=MSO_ANCHOR.MIDDLE)

    # Right card: Explicit Limitations
    add_card(slide, 7.68, 1.28, 5.00, 5.36, fill=AMBER_SOFT, border=RGBColor(0xFC, 0xD3, 0x4D), accent_color=AMBER, accent_side="top", accent_thickness=0.07)
    add_text(slide, "STUDY LIMITATIONS", 7.96, 1.50, 4.44, 0.30, size=11.5, font=MONO, bold=True, color=AMBER_DARK)
    limits = [
        ("3 benchmarks only", "Covers D1, D2, and Cora (mirror variant) rather than all 18 paper datasets."),
        ("Perfect oracle verifier", "Ground-truth labels simulate error-free verification; real learned matchers introduce noise."),
        ("No significance tests", "42 grid settings are correlated conditions, not independent random trials."),
        ("Single-machine profiling", "Runtime and RSS measurements are bounded to one hardware/OS environment."),
    ]
    for idx, (head, desc) in enumerate(limits):
        ly = 1.98 + idx * 1.12
        add_card(slide, 7.96, ly, 4.44, 0.96, fill=CARD, border=RGBColor(0xFD, 0xE6, 0x8A))
        add_text(slide, head, 8.16, ly + 0.10, 4.04, 0.28, size=14, font=SANS, bold=True, color=INK)
        add_text(slide, desc, 8.16, ly + 0.40, 4.04, 0.50, size=12, font=SANS, color=MUTED, line_spacing=1.18)
    add_notes(slide, "Be honest and precise about what did and did not reproduce. This is a replication course: documenting deviations is part of the grade.")


def build_slide_15(prs) -> None:
    """Slide 15: Lessons Learned & Conclusion (Yihui Li)."""
    slide = new_slide(prs, "Lessons Learned & Conclusion", "Yihui Li", "~/dsc5003/slides/15-lessons.md", 15)

    # Top row: 3 numbered takeaway lesson cards
    lessons = [
        (
            "01",
            "Separate Candidates from Scheduling",
            "Always measure candidate recall independently from ordering quality - Restaurants (poor early order) and Cora (16.09% candidate ceiling) fail in opposite ways.",
            BLUE,
        ),
        (
            "02",
            "Verify Metrics in Code, Not Names",
            "Identical metric labels (AUC, Hybrid) do not guarantee identical integration or tie-breaking conventions - inspect and test the reference code directly.",
            CYAN,
        ),
        (
            "03",
            "Engineer for Reproducibility",
            "Trustworthy replication requires pinned commit hashes, deterministic tie-breaking, checksum verification, and explicit measurement boundaries.",
            GREEN,
        ),
    ]
    cw, gap = 3.81, 0.30
    for idx, (num, title, body, color) in enumerate(lessons):
        cx = 0.65 + idx * (cw + gap)
        add_card(slide, cx, 1.28, cw, 3.42, fill=CARD, border=BORDER, accent_color=color, accent_side="top", accent_thickness=0.075)
        add_pill(slide, f"LESSON {num}", cx + 0.22, 1.54, 1.32, 0.32, ZEBRA, color, size=10.5)
        add_text(slide, title, cx + 0.22, 2.00, cw - 0.44, 0.68, size=17, font=SANS, bold=True, color=INK, line_spacing=1.18)
        add_rect(slide, cx + 0.22, 2.76, cw - 0.44, 0.012, RGBColor(0xE2, 0xE8, 0xF0))
        add_text(slide, body, cx + 0.22, 2.90, cw - 0.44, 1.66, size=13.5, font=SANS, color=BODY, line_spacing=1.24)

    # Bottom verification & closing banner
    add_card(slide, 0.65, 5.00, 12.03, 1.66, fill=CODE_BG, border=BLUE_DARK)
    add_text(
        slide,
        "$ verify --clean-env",
        x=0.96,
        y=5.18,
        w=5.0,
        h=0.28,
        size=11.5,
        font=MONO,
        bold=True,
        color=CODE_GREEN,
    )
    add_text(
        slide,
        "Reproduced in a fresh clean environment: 120 baseline rows, 1,680 grid rows, and 75 resource jobs (max error = 0.0).",
        x=0.96,
        y=5.52,
        w=11.40,
        h=0.40,
        size=14.5,
        font=SANS,
        bold=True,
        color=WHITE,
    )
    add_rect(slide, 0.96, 6.02, 11.40, 0.012, RGBColor(0x33, 0x41, 0x55))
    add_text(
        slide,
        "Code & full technical report:  github.com/kelvinhh/progressive_entity_matching",
        x=0.96,
        y=6.14,
        w=7.6,
        h=0.34,
        size=12,
        font=MONO,
        color=CODE_CYAN,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_text(
        slide,
        "// thank you - questions welcome",
        x=8.70,
        y=6.14,
        w=3.66,
        h=0.34,
        size=12.5,
        font=MONO,
        bold=True,
        color=CODE_GREEN,
        align=PP_ALIGN.RIGHT,
        valign=MSO_ANCHOR.MIDDLE,
    )
    add_notes(slide, "Close with the three lessons and the repository link. Then invite questions.")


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
    build_slide_15(prs)

    # Sync all 15 slides' speaker notes directly from presentation/script.md
    for slide_no, slide in enumerate(prs.slides, 1):
        if slide_no in SCRIPT_NOTES:
            slide.notes_slide.notes_text_frame.text = SCRIPT_NOTES[slide_no]

    prs.save(OUT)
    print(f"Saved {OUT} with {TOTAL} slides")


if __name__ == "__main__":
    main()
