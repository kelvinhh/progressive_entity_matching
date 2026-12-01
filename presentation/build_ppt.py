#!/usr/bin/env python3
"""Build the DSC-5003 presentation deck with python-pptx.

Bright tech theme: light blue-gray background, saturated blue title bars,
cyan/green accents. Typography: monospace (Consolas) for terminal elements —
titles, paths, tags, table headers — and a clean sans (Segoe UI) for body
text. Layout: structured accent bars, aligned agenda table, balanced
figure/bullet columns. Reads measured numbers from the result CSVs and embeds
the landscape figures from results/figures/, so slides stay consistent with
the technical report. Speaker notes hold the spoken script; the full script
is in script.md.

Run from the repository root with a Python that has python-pptx:
    python3 presentation/build_ppt.py
"""
from __future__ import annotations

import csv
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation" / "DSC5003-presentation.pptx"

# Bright tech palette
BG = RGBColor(0xF6, 0xF9, 0xFC)      # light blue-gray
PANEL = RGBColor(0xFF, 0xFF, 0xFF)   # card
PANEL2 = RGBColor(0xEE, 0xF4, 0xFB)  # zebra row
CYAN = RGBColor(0x08, 0x91, 0xB2)    # accent cyan
CYAN_DIM = RGBColor(0x25, 0x63, 0xEB)  # vivid blue (title bar / table header)
GREEN = RGBColor(0x05, 0x96, 0x69)   # secondary accent
AMBER = RGBColor(0xD9, 0x77, 0x06)   # warning/highlight
TEXT = RGBColor(0x0F, 0x17, 0x2A)    # body text
DIM = RGBColor(0x64, 0x74, 0x8B)     # muted text
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xEF, 0x44, 0x44)
PALE_BLUE = RGBColor(0xDB, 0xEA, 0xFE)
HAIRLINE = RGBColor(0xBF, 0xDB, 0xFE)

MONO = "Consolas"      # terminal font; falls back to Menlo on macOS
SANS = "Segoe UI"      # body font; falls back to a system sans on macOS

DATASET_LABELS = {
    "d1_restaurants": "Restaurants (D1)",
    "d2_abt_buy": "Abt\u2013Buy (D2)",
    "cora_large_variant": "Cora mirror variant",
}
TRUTH_COUNTS = {"d1_restaurants": 89, "d2_abt_buy": 1076, "cora_large_variant": 62891}


def read_csv(name):
    with (ROOT / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


BASELINE = read_csv("results/fixed_baseline_metrics.csv")
RESOURCES = read_csv("results/resource_summary.csv")


def baseline_recall(dataset):
    selected = [r for r in BASELINE if r["dataset"] == dataset and int(r["budget"]) == TRUTH_COUNTS[dataset]]
    return {r["strategy"]: float(r["recall"]) for r in selected}


def image_size(path):
    with Image.open(path) as image:
        return image.size


def add_picture(slide, path, max_w, max_h, x=None, y=None):
    w, h = image_size(path)
    scale = min(max_w / w, max_h / h)
    w, h = w * scale, h * scale
    if x is None:
        x = (13.333 - w) / 2
    if y is None:
        y = (7.5 - h) / 2
    picture = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    picture.line.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
    picture.line.width = Pt(1)
    return x, y, w, h


def terminal_bar(slide, prs, title, presenter, path_label):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.04))
    bar.fill.solid()
    bar.fill.fore_color.rgb = CYAN_DIM
    bar.line.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
    bar.line.width = Pt(0.75)
    for i, color in enumerate([RED, AMBER, GREEN]):
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.42 + 0.32 * i), Inches(0.40), Inches(0.2), Inches(0.2))
        dot.fill.solid()
        dot.fill.fore_color.rgb = color
        dot.line.fill.background()
    tbox = slide.shapes.add_textbox(Inches(1.65), Inches(0.16), Inches(8.9), Inches(0.72))
    paragraph = tbox.text_frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = title
    run.font.size = Pt(19.5)
    run.font.bold = True
    run.font.name = MONO
    run.font.color.rgb = WHITE
    pathbox = slide.shapes.add_textbox(Inches(10.0), Inches(0.32), Inches(3.15), Inches(0.4))
    ppath = pathbox.text_frame.paragraphs[0]
    ppath.alignment = PP_ALIGN.RIGHT
    prun = ppath.add_run()
    prun.text = path_label
    prun.font.size = Pt(10.5)
    prun.font.name = MONO
    prun.font.color.rgb = PALE_BLUE
    if presenter:
        pbox = slide.shapes.add_textbox(Inches(10.0), Inches(0.62), Inches(3.15), Inches(0.35))
        ppara = pbox.text_frame.paragraphs[0]
        ppara.alignment = PP_ALIGN.RIGHT
        prun = ppara.add_run()
        prun.text = "presenter: " + presenter
        prun.font.size = Pt(10.5)
        prun.font.name = MONO
        prun.font.color.rgb = PALE_BLUE


def add_footer(slide, page_no, total):
    box = slide.shapes.add_textbox(Inches(0.42), Inches(7.12), Inches(6.0), Inches(0.3))
    paragraph = box.text_frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = "~/dsc5003/group-project"
    run.font.size = Pt(10)
    run.font.name = MONO
    run.font.color.rgb = DIM
    pagebox = slide.shapes.add_textbox(Inches(11.6), Inches(7.12), Inches(1.3), Inches(0.3))
    ppage = pagebox.text_frame.paragraphs[0]
    ppage.alignment = PP_ALIGN.RIGHT
    prun = ppage.add_run()
    prun.text = f"{page_no:02d}/{total:02d}"
    prun.font.size = Pt(10)
    prun.font.name = MONO
    prun.font.color.rgb = CYAN


def add_accent_bar(slide, x=0.5, y=1.5, h=5.1, color=CYAN):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.055), Inches(h))
    bar.fill.solid()
    bar.fill.fore_color.rgb = color
    bar.line.fill.background()


def add_slide(prs, title, presenter, path_label, page_no, total, accent=True):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = BG
    terminal_bar(slide, prs, title, presenter, path_label)
    if accent:
        add_accent_bar(slide)
    add_footer(slide, page_no, total)
    return slide


def add_bullets(slide, items, x=0.85, y=1.5, w=11.9, h=5.35, size=16):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    for index, item in enumerate(items):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.space_after = Pt(13)
        paragraph.line_spacing = 1.12
        if isinstance(item, tuple):
            text, level = item
        else:
            text, level = item, 0
        marker = paragraph.add_run()
        marker.text = "> " if level == 0 else "    - "
        marker.font.size = Pt(size if level == 0 else size - 2.5)
        marker.font.name = MONO
        marker.font.bold = True
        marker.font.color.rgb = CYAN if level == 0 else DIM
        run = paragraph.add_run()
        run.text = text
        run.font.size = Pt(size if level == 0 else size - 2.5)
        run.font.name = SANS
        run.font.color.rgb = TEXT if level == 0 else DIM
    return box


def add_table(slide, rows, x, y, w, col_widths, size=12.5, header_fill=CYAN_DIM, align_center=True):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(0.48 * len(rows)))
    table = shape.table
    for col, width in enumerate(col_widths):
        table.columns[col].width = Inches(width)
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            cell.text = str(value)
            for paragraph in cell.text_frame.paragraphs:
                if align_center:
                    paragraph.alignment = PP_ALIGN.CENTER
                paragraph.line_spacing = 1.05
                for run in paragraph.runs:
                    run.font.size = Pt(size)
                    run.font.name = MONO if i == 0 else SANS
                    run.font.bold = (i == 0)
                    run.font.color.rgb = WHITE if i == 0 else TEXT
            cell.fill.solid()
            cell.fill.fore_color.rgb = header_fill if i == 0 else (PANEL2 if i % 2 else PANEL)
            cell.margin_top = Pt(6)
            cell.margin_bottom = Pt(6)
    return shape


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def add_tag(slide, text, x=0.85, y=6.45, color=GREEN):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(5.6), Inches(0.4))
    paragraph = box.text_frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = text
    run.font.size = Pt(11)
    run.font.name = MONO
    run.font.bold = True
    run.font.color.rgb = color


TOTAL = 15


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # 1 — Title (terminal boot screen)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = BG
    watermark = slide.shapes.add_textbox(Inches(8.4), Inches(0.5), Inches(4.5), Inches(2.5))
    wpara = watermark.text_frame.paragraphs[0]
    wpara.alignment = PP_ALIGN.RIGHT
    wrun = wpara.add_run()
    wrun.text = ">_"
    wrun.font.size = Pt(120)
    wrun.font.name = MONO
    wrun.font.bold = True
    wrun.font.color.rgb = PALE_BLUE
    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(1.0), Inches(0.09), Inches(2.2))
    rule.fill.solid()
    rule.fill.fore_color.rgb = CYAN_DIM
    rule.line.fill.background()
    tbox = slide.shapes.add_textbox(Inches(1.15), Inches(0.95), Inches(10.6), Inches(2.4))
    frame = tbox.text_frame
    frame.word_wrap = True
    p1 = frame.paragraphs[0]
    r1 = p1.add_run()
    r1.text = "PROGRESSIVE ENTITY MATCHING"
    r1.font.size = Pt(34)
    r1.font.bold = True
    r1.font.name = MONO
    r1.font.color.rgb = CYAN_DIM
    p2 = frame.add_paragraph()
    p2.space_before = Pt(10)
    r2 = p2.add_run()
    r2.text = "A Design Space Exploration \u2014 Focused Replication"
    r2.font.size = Pt(19)
    r2.font.name = SANS
    r2.font.color.rgb = TEXT
    p3 = frame.add_paragraph()
    p3.space_before = Pt(6)
    r3 = p3.add_run()
    r3.text = "Maciejewski, Nikoletos, Papadakis & Velegrakis \u00b7 PACMMOD 3(1), Art. 65 \u00b7 SIGMOD 2025"
    r3.font.size = Pt(12.5)
    r3.font.name = MONO
    r3.font.color.rgb = DIM
    p4 = frame.add_paragraph()
    p4.space_before = Pt(4)
    r4 = p4.add_run()
    r4.text = "DSC-5003 \u00b7 TRACK 2 \u00b7 GROUP PROJECT"
    r4.font.size = Pt(12.5)
    r4.font.name = MONO
    r4.font.color.rgb = GREEN
    divider = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1.15), Inches(3.62), Inches(10.8), Inches(0.014))
    divider.fill.solid()
    divider.fill.fore_color.rgb = HAIRLINE
    divider.line.fill.background()
    mbox = slide.shapes.add_textbox(Inches(1.15), Inches(3.85), Inches(5.3), Inches(0.4))
    mp = mbox.text_frame.paragraphs[0]
    mr = mp.add_run()
    mr.text = "$ team --list"
    mr.font.size = Pt(13)
    mr.font.name = MONO
    mr.font.bold = True
    mr.font.color.rgb = GREEN
    members_left = ["Pan Haonian (60029039)", "WANG Yashi (60926887)", "LIN Zhijian (60506371)"]
    members_right = ["Tao Shen (60797526)", "Yihui Li (60451042)"]
    for col, members in ((1.15, members_left), (6.85, members_right)):
        box = slide.shapes.add_textbox(Inches(col), Inches(4.35), Inches(5.4), Inches(2.2))
        bframe = box.text_frame
        bframe.word_wrap = True
        for index, name in enumerate(members):
            para = bframe.paragraphs[0] if index == 0 else bframe.add_paragraph()
            para.space_after = Pt(8)
            marker = para.add_run()
            marker.text = "> "
            marker.font.size = Pt(15)
            marker.font.name = MONO
            marker.font.bold = True
            marker.font.color.rgb = CYAN
            run = para.add_run()
            run.text = name
            run.font.size = Pt(15)
            run.font.name = MONO
            run.font.color.rgb = TEXT
    footnote = slide.shapes.add_textbox(Inches(1.15), Inches(6.95), Inches(10.5), Inches(0.35))
    fpara = footnote.text_frame.paragraphs[0]
    frun = fpara.add_run()
    frun.text = "all members \u00b7 Data Science \u00b7 github.com/kelvinhh/progressive_entity_matching"
    frun.font.size = Pt(11)
    frun.font.name = MONO
    frun.font.color.rgb = DIM
    add_notes(slide, "Title slide. Everyone is on screen. The presenter names the team and the paper.")
    add_footer(slide, 1, TOTAL)

    # 2 — Agenda (aligned table)
    slide = add_slide(prs, "agenda", "", "~/dsc5003/agenda.md", 2, TOTAL, accent=False)
    agenda = [
        ["#", "Topic", "Presenter"],
        ["01", "Background + paper design space", "Pan Haonian"],
        ["02", "Implementation: candidates & weighting", "Pan Haonian"],
        ["03", "Scheduling: EC / BFS / DFS / Hybrid", "WANG Yashi"],
        ["04", "Correctness & reference audit", "WANG Yashi, LIN Zhijian"],
        ["05", "Datasets & benchmark preparation", "LIN Zhijian"],
        ["06", "Results: baseline, sweep, resources", "Tao Shen"],
        ["07", "Comparison, limitations, lessons", "Yihui Li"],
    ]
    shape = slide.shapes.add_table(len(agenda), 3, Inches(1.0), Inches(1.55), Inches(11.3), Inches(0.52 * len(agenda)))
    table = shape.table
    for col, width in enumerate([1.0, 7.3, 3.0]):
        table.columns[col].width = Inches(width)
    for i, row in enumerate(agenda):
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            cell.text = str(value)
            for paragraph in cell.text_frame.paragraphs:
                paragraph.line_spacing = 1.05
                paragraph.alignment = PP_ALIGN.LEFT if j != 0 else PP_ALIGN.CENTER
                if j == 2 and i > 0:
                    paragraph.alignment = PP_ALIGN.RIGHT
                for run in paragraph.runs:
                    run.font.size = Pt(13.5)
                    run.font.name = MONO if j == 0 else (SANS if j == 1 else MONO)
                    run.font.bold = (i == 0 or j == 0)
                    run.font.color.rgb = WHITE if i == 0 else (CYAN if j == 0 else (TEXT if j == 1 else DIM))
            cell.fill.solid()
            cell.fill.fore_color.rgb = CYAN_DIM if i == 0 else (PANEL2 if i % 2 else PANEL)
            cell.margin_top = Pt(7)
            cell.margin_bottom = Pt(7)
    add_notes(slide, "One presenter hands over to the next at each numbered point. Keep transitions short.")

    # 3 — Background (Pan)
    slide = add_slide(prs, "entity_matching.md", "Pan Haonian", "~/dsc5003/slides/03-background.md", 3, TOTAL)
    add_bullets(slide, [
        "Entity matching: find records that refer to the same real-world entity (products, papers, businesses).",
        "All-pairs comparison is quadratic and too expensive in practice.",
        "Progressive entity matching: return matched pairs continuously, most promising pairs first.",
        "Core question: how many true matches can we discover before the comparison budget runs out?",
    ], size=17)
    add_tag(slide, "// problem")
    add_notes(slide, "Introduce entity matching with a concrete example (two product listings). Explain that progressive matching is about ordering, not just accuracy.")

    # 4 — Paper design space (Pan)
    slide = add_slide(prs, "design_space.py", "Pan Haonian", "~/dsc5003/slides/04-paper.py", 4, TOTAL)
    add_table(slide, [
        ["Stage", "Question", "Examples"],
        ["Filtering", "Which pairs could match?", "blocking, nearest-neighbor join"],
        ["Weighting", "How similar is each pair?", "TF-IDF cosine, embeddings"],
        ["Scheduling", "Which pair to compare next?", "EC, BFS, DFS, Hybrid"],
        ["Matching", "Are the two records the same?", "learned matcher, rules"],
    ], 0.9, 1.45, 11.5, [2.2, 4.4, 4.9], size=13)
    add_bullets(slide, [
        ("Contribution: a design-space framework + large experimental exploration (10 linkage + 8 dedup datasets).", 0),
    ], y=4.5, h=1.4, size=14.5)
    add_notes(slide, "Explain that the paper combines many pipeline options and evaluates them together. Our replication focuses on one Join-family pipeline and the four static schedulers.")

    # 5 — Scope (Pan)
    slide = add_slide(prs, "scope.cfg", "Pan Haonian", "~/dsc5003/slides/05-scope.cfg", 5, TOTAL)
    add_bullets(slide, [
        "Focused, controlled subset: one lightweight Join-family candidate generator + four static schedulers.",
        "All schedulers receive identical candidates and weights in each configuration.",
        "Ground-truth labels simulate a perfect verifier, matching the paper's evaluation setting.",
        "Excluded: neural embeddings, learned verification, full Blocking/Sorting space, streaming.",
        "Result: a ranked list of candidate pairs, evaluated by recall at budget B.",
    ], size=16)
    add_notes(slide, "State clearly what we did and did not replicate. The controlled setting isolates ordering quality from candidate-generation changes.")

    # 6 — Filtering & weighting (Pan)
    slide = add_slide(prs, "candidates.py", "Pan Haonian", "~/dsc5003/src/pem/candidates.py", 6, TOTAL)
    add_bullets(slide, [
        "Normalize: NFKC, case folding, whitespace compression; concatenate attributes, drop IDs.",
        "Character n-grams (3 or 5) with TF-IDF weighting over the joint corpus.",
        "Cosine similarity via an inverted index; keep top-k positive-overlap neighbors per query.",
        "Linkage: index one side or both; deduplication: shared index, no self-pairs, canonicalize.",
        "Sparse dictionaries instead of a dense Cartesian matrix; work depends on postings visited.",
    ], size=15)
    add_tag(slide, "// idf(t) = ln((1+N)/(1+df(t))) + 1")
    add_notes(slide, "Walk through one formula on the whiteboard if time permits: idf and cosine. Mention that candidate recall is measured separately because it caps everything else.")

    # 7 — Scheduling (Yashi)
    slide = add_slide(prs, "scheduling.py", "WANG Yashi", "~/dsc5003/src/pem/scheduling.py", 7, TOTAL)
    add_table(slide, [
        ["Method", "Ordering rule", "Cost"],
        ["EC", "Sort all edges by weight, take budget prefix", "O(E log E)"],
        ["DFS", "Rank nodes by mean edge weight; exhaust each neighborhood", "O(E + V log V + \u03a3 d log d)"],
        ["BFS", "Same node ranking; one edge per node per round", "O(E + V log V + \u03a3 d log d)"],
        ["Hybrid", "Best edge of every node first (global sort), then node-mean order", "O(E log E)"],
    ], 0.9, 1.45, 11.5, [1.7, 6.4, 3.4], size=12.5)
    add_tag(slide, "// static ranking \u00b7 no feedback from verification", y=4.75)
    add_notes(slide, "Emphasize: BFS/DFS here schedule candidate neighborhoods, they are not graph traversal. Ranking is static; verification outcomes do not update it.")

    # 8 — Correctness (Yashi)
    slide = add_slide(prs, "tests/green.log", "WANG Yashi", "~/dsc5003/tests", 8, TOTAL)
    add_bullets(slide, [
        "29 unit tests: hand-computed orders, budget prefixes, ties, duplicate removal, sparse vs exhaustive join.",
        "AUC metric verified against the actual pinned pyJedAI implementation (40 cases, 1e-12).",
        "Executable audit: 1,888 strategy/budget cases on 100 random graphs + 3 real candidate graphs.",
        "Found a real discrepancy: paper Hybrid emits each node's best edge in global order; the pinned library emits them in node-mean order \u2014 we kept the paper's version and documented it.",
    ], size=15)
    add_tag(slide, "// OK \u00b7 29 passed")
    add_notes(slide, "The Hybrid discrepancy is a strong point: we did not silently pick whichever variant looked better. Metric conventions were checked in code, not assumed from names.")

    # 9 — Datasets (Lin)
    slide = add_slide(prs, "benchmarks.json", "LIN Zhijian", "~/dsc5003/configs/benchmarks", 9, TOTAL)
    add_table(slide, [
        ["Dataset", "Records", "True pairs", "Relation to paper"],
        ["Restaurants (D1)", "339 / 2,256", "89", "Same counts as Table 1"],
        ["Abt\u2013Buy (D2)", "1,076 / 1,076", "1,076", "Same counts as Table 1"],
        ["Cora mirror variant", "1,879", "62,891", "Different version"],
    ], 0.9, 1.45, 11.5, [3.0, 2.6, 2.2, 3.7], size=13)
    add_bullets(slide, [
        "Inputs pinned to pyJedAI commit eb446095f921af3207bbefd570cc65e818194419; length, blob SHA, SHA-256 verified.",
        "Budgets follow the paper: B = i \u00d7 |ground truth| for i = 1..10.",
    ], y=3.85, h=2.0, size=14)
    add_notes(slide, "Explain that Cora differs from the paper's copy (1,879 records / 62,891 pairs vs 1,878 / 62,892), so we label it a mirror variant instead of pretending it matches.")

    # 10 — Reference audit (Lin)
    slide = add_slide(prs, "audit_reference.py", "LIN Zhijian", "~/dsc5003/scripts/audit_reference.py", 10, TOTAL)
    add_bullets(slide, [
        "Reference code never copied into core; used only in checksum-verified comparison scripts.",
        "Component checks: EC/BFS/DFS match the full D1/D2 sequences with aligned IDs; Cora differs by design (neighborhood endpoints).",
        "Documented deviations: vectorizer path, k-tie handling, string vs numeric IDs.",
        "Raw data stays out of version control (dataset license unresolved); acquisition script is reproducible.",
    ], size=15)
    add_tag(slide, "// provenance: hashes + env + timing recorded per run")
    add_notes(slide, "Provenance is a selling point: every experiment records input hashes, parameters, environment, and timing boundaries.")

    # 11 — Baseline results (Tao)
    d2 = baseline_recall("d2_abt_buy")
    d1 = baseline_recall("d1_restaurants")
    cora = baseline_recall("cora_large_variant")
    slide = add_slide(prs, "baseline.csv", "Tao Shen", "~/dsc5003/results/fixed_baseline_metrics.csv", 11, TOTAL)
    add_table(slide, [
        ["Dataset / B", "EC", "BFS", "DFS", "Hybrid"],
        ["Restaurants / 89", f"{d1['EC']:.4f}", f"{d1['BFS']:.4f}", f"{d1['DFS']:.4f}", f"{d1['Hybrid']:.4f}"],
        ["Abt\u2013Buy / 1,076", f"{d2['EC']:.4f}", f"{d2['BFS']:.4f}", f"{d2['DFS']:.4f}", f"{d2['Hybrid']:.4f}"],
        ["Cora / 62,891", f"{cora['EC']:.4f}", f"{cora['BFS']:.4f}", f"{cora['DFS']:.4f}", f"{cora['Hybrid']:.4f}"],
    ], 1.2, 1.4, 10.9, [3.3, 1.9, 1.9, 1.9, 1.9], size=13)
    add_bullets(slide, [
        "Abt\u2013Buy: ordering clearly matters \u2014 BFS and Hybrid 84.76% vs EC 63.85% and DFS 9.94%.",
        "Restaurants: candidate recall 100% but early ordering poor (78 of 89 pairs have cosine > 0.999999).",
        "Cora: candidate recall only 16.09% \u2014 no scheduler can recover discarded pairs.",
    ], y=3.75, h=2.9, size=13.5)
    add_notes(slide, "Lead with Abt-Buy: it shows the scheduling effect. Then explain the two failure modes: bad ordering (D1) vs bad candidates (Cora).")

    # 12 — Sweep (Tao): figure left, takeaways right
    slide = add_slide(prs, "sweep_42_settings", "Tao Shen", "~/dsc5003/results/sweep_metrics.csv", 12, TOTAL, accent=False)
    add_picture(slide, ROOT / "results/figures/scheduling_sensitivity.png", 7.9, 5.1, x=0.35, y=1.3)
    add_bullets(slide, [
        "Grid: 3/5-grams \u00d7 k=1/5/10 \u00d7 indexing direction; 18 linkage settings + 6 dedup per dataset.",
        "Candidate generation matters: bilateral indexing lifts D2 candidate recall 98.70% \u2192 99.54%.",
        "Cora: k=1\u21925\u219210 raises candidate recall 2.08% \u2192 8.94% \u2192 16.09%; 5-grams do not remove the ceiling.",
        "Every setting reported; no label-tuned setting presented as independently validated.",
    ], x=8.55, y=1.45, w=4.45, h=5.3, size=12.5)
    add_notes(slide, "Each dot is one setting's mean fixed-budget PR across ten budgets. Stress that settings are correlated conditions, not independent repeats.")

    # 13 — Resources (Tao): figure left, takeaways right
    slide = add_slide(prs, "resource_profiling", "Tao Shen", "~/dsc5003/results/resource_summary.csv", 13, TOTAL, accent=False)
    add_picture(slide, ROOT / "results/figures/resource_comparison.png", 7.7, 5.1, x=0.4, y=1.3)
    add_bullets(slide, [
        "Five fresh-process trials per stage; randomized job order; output signatures verified.",
        "Candidate generation dominates: 66 ms (D1), 983 ms (D2), 8.31 s (Cora).",
        "Schedulers: 1.5\u20131.9 ms (D1), 5.1\u20138.2 ms (D2), 13.7\u201323.5 ms (Cora).",
        "Time excludes loading/startup; RSS includes full worker lifetime \u2014 two different boundaries.",
    ], x=8.45, y=1.45, w=4.55, h=5.3, size=12.5)
    add_notes(slide, "Point out that even though schedulers are fast, total preprocessing still matters, and changing the scheduler can change early recall substantially.")

    # 14 — Comparison & limitations (Yihui)
    slide = add_slide(prs, "diff paper.md", "Yihui Li", "~/dsc5003/slides/14-comparison.md", 14, TOTAL)
    add_bullets(slide, [
        "Paper \u00a77.3: strong Join-family BFS on D2, different best ordering on D1 (per-scheduler tuning).",
        "Qualitative behavior compatible; exact numerical reproduction not claimed.",
        "Why: input versions, IDF smoothing, similarity function, tie handling, Hybrid spec, AUC integration, dependency revision.",
        "Limits: 3 datasets (Cora is a variant), perfect oracle, no statistical significance claim, one machine.",
    ], size=15)
    add_notes(slide, "Be honest and precise about what did and did not reproduce. This is a replication course: documenting deviations is part of the grade.")

    # 15 — Lessons & conclusion (Yihui)
    slide = add_slide(prs, "lessons_learned.md", "Yihui Li", "~/dsc5003/slides/15-lessons.md", 15, TOTAL)
    add_bullets(slide, [
        "01  Separate candidate recall from scheduling effectiveness \u2014 D1 vs Cora are opposite failures.",
        "02  Metric names do not guarantee integration conventions \u2014 check the actual code.",
        "03  Reproducibility needs pinned inputs, deterministic tie-breaking, documented measurement boundaries.",
        "Reproduced: 120 baseline rows, 1,680 grid rows, 75 resource jobs in a fresh clean environment (max error 0.0).",
        "Code + full report: github.com/kelvinhh/progressive_entity_matching",
    ], size=14.5)
    add_tag(slide, "// thank you \u00b7 questions welcome", color=CYAN)
    add_notes(slide, "Close with the three lessons and the repository link. Then invite questions.")

    prs.save(OUT)
    print(f"Saved {OUT} with {TOTAL} slides")


if __name__ == "__main__":
    main()
