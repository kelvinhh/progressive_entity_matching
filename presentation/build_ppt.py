#!/usr/bin/env python3
"""Build the DSC-5003 presentation deck with python-pptx.

Reads measured numbers from the result CSVs and embeds the landscape figures
from results/figures/, so slides stay consistent with the technical report.
Speaker notes hold the spoken script; the full script is in script.md.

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

INK = RGBColor(0x1D, 0x29, 0x39)
BLUE = RGBColor(0x1C, 0x42, 0x5F)
ACCENT = RGBColor(0x2E, 0x86, 0xAB)
GREY = RGBColor(0x58, 0x67, 0x7B)
LIGHT = RGBColor(0xF3, 0xF5, 0xF7)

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


def resource_row(dataset, stage):
    row = next(r for r in RESOURCES if r["dataset"] == dataset and r["stage"] == stage)
    return float(row["seconds_median"]) * 1000, float(row["peak_rss_mib_median"])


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
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    return x, y, w, h


def add_slide(prs, title, presenter):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE
    bar.line.fill.background()
    tbox = slide.shapes.add_textbox(Inches(0.55), Inches(0.12), Inches(11.0), Inches(0.85))
    paragraph = tbox.text_frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = title
    run.font.size = Pt(27)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    if presenter:
        pbox = slide.shapes.add_textbox(Inches(10.0), Inches(0.34), Inches(3.0), Inches(0.45))
        ppara = pbox.text_frame.paragraphs[0]
        ppara.alignment = PP_ALIGN.RIGHT
        prun = ppara.add_run()
        prun.text = presenter
        prun.font.size = Pt(13)
        prun.font.color.rgb = RGBColor(0xBF, 0xD3, 0xE2)
    return slide


def add_bullets(slide, items, x=0.7, y=1.35, w=11.9, h=5.7, size=17):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    for index, item in enumerate(items):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.space_after = Pt(10)
        if isinstance(item, tuple):
            text, level = item
        else:
            text, level = item, 0
        run = paragraph.add_run()
        run.text = ("\u2022  " if level == 0 else "\u2013  ") + text
        run.font.size = Pt(size if level == 0 else size - 2.5)
        run.font.color.rgb = INK if level == 0 else GREY
    return box


def add_table(slide, rows, x, y, w, col_widths, size=13, header_fill=BLUE):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(0.5 * len(rows)))
    table = shape.table
    for col, width in enumerate(col_widths):
        table.columns[col].width = Inches(width)
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = table.cell(i, j)
            cell.text = str(value)
            for paragraph in cell.text_frame.paragraphs:
                paragraph.alignment = PP_ALIGN.CENTER
                for run in paragraph.runs:
                    run.font.size = Pt(size)
                    run.font.bold = (i == 0)
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else INK
            cell.fill.solid()
            cell.fill.fore_color.rgb = header_fill if i == 0 else (LIGHT if i % 2 else RGBColor(0xFF, 0xFF, 0xFF))
    return shape


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def add_footer(slide, text="Progressive Entity Matching \u00b7 DSC-5003 Track 2"):
    box = slide.shapes.add_textbox(Inches(0.55), Inches(7.08), Inches(12.2), Inches(0.35))
    paragraph = box.text_frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = text
    run.font.size = Pt(10)
    run.font.color.rgb = GREY


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # 1 — Title
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(3.6))
    band.fill.solid()
    band.fill.fore_color.rgb = BLUE
    band.line.fill.background()
    tbox = slide.shapes.add_textbox(Inches(0.9), Inches(0.75), Inches(11.5), Inches(2.4))
    frame = tbox.text_frame
    frame.word_wrap = True
    p1 = frame.paragraphs[0]
    r1 = p1.add_run()
    r1.text = "Progressive Entity Matching: A Design Space Exploration"
    r1.font.size = Pt(34)
    r1.font.bold = True
    r1.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    p2 = frame.add_paragraph()
    r2 = p2.add_run()
    r2.text = "A Focused Replication \u00b7 Maciejewski, Nikoletos, Papadakis & Velegrakis, PACMMOD 3(1), Art. 65 (SIGMOD 2025)"
    r2.font.size = Pt(17)
    r2.font.color.rgb = RGBColor(0xBF, 0xD3, 0xE2)
    p3 = frame.add_paragraph()
    r3 = p3.add_run()
    r3.text = "DSC-5003 \u00b7 Track 2 \u00b7 Group Project"
    r3.font.size = Pt(15)
    r3.font.color.rgb = RGBColor(0xBF, 0xD3, 0xE2)
    members = [
        "Pan Haonian (60029039)", "WANG Yashi (60926887)", "LIN Zhijian (60506371)",
        "Tao Shen (60797526)", "Yihui Li (60451042)",
    ]
    mbox = slide.shapes.add_textbox(Inches(0.9), Inches(4.0), Inches(11.5), Inches(2.6))
    mframe = mbox.text_frame
    mframe.word_wrap = True
    mp = mframe.paragraphs[0]
    mr = mp.add_run()
    mr.text = "Group members \u00b7 all Data Science"
    mr.font.size = Pt(14)
    mr.font.bold = True
    mr.font.color.rgb = BLUE
    for name in members:
        para = mframe.add_paragraph()
        run = para.add_run()
        run.text = name
        run.font.size = Pt(18)
        run.font.color.rgb = INK
    add_notes(slide, "Title slide. Everyone is on screen. The presenter names the team and the paper.")
    add_footer(slide)

    # 2 — Outline & presenter assignment
    slide = add_slide(prs, "Outline and Presenter Assignment", "")
    add_bullets(slide, [
        "1. Background and the paper's design space \u2014 Pan Haonian",
        "2. Implementation: candidate generation and weighting \u2014 Pan Haonian",
        "3. Scheduling algorithms: EC / BFS / DFS / Hybrid \u2014 WANG Yashi",
        "4. Correctness validation and reference audit \u2014 WANG Yashi, LIN Zhijian",
        "5. Datasets and benchmark preparation \u2014 LIN Zhijian",
        "6. Results: baseline, sensitivity sweep, resources \u2014 Tao Shen",
        "7. Comparison, limitations, and lessons \u2014 Yihui Li",
    ], size=20)
    add_notes(slide, "One presenter hands over to the next at each numbered point. Keep transitions short.")
    add_footer(slide)

    # 3 — Background (Pan)
    slide = add_slide(prs, "Entity Matching and the Budget Problem", "Pan Haonian")
    add_bullets(slide, [
        "Entity matching: find records that refer to the same real-world entity (products, papers, businesses).",
        "All-pairs comparison is quadratic and too expensive in practice.",
        "Progressive entity matching: return matched pairs continuously, with the most promising pairs first.",
        "Core question: how many true matches can we discover before the comparison budget runs out?",
    ], size=19)
    add_notes(slide, "Introduce entity matching with a concrete example (two product listings). Explain that progressive matching is about ordering, not just accuracy.")
    add_footer(slide)

    # 4 — Paper design space (Pan)
    slide = add_slide(prs, "The Paper's Four-Stage Design Space", "Pan Haonian")
    add_table(slide, [
        ["Stage", "Question", "Examples"],
        ["Filtering", "Which pairs could match?", "blocking, nearest-neighbor join"],
        ["Weighting", "How similar is each pair?", "TF-IDF cosine, embeddings"],
        ["Scheduling", "Which pair to compare next?", "EC, BFS, DFS, Hybrid"],
        ["Matching", "Are the two records the same?", "learned matcher, rules"],
    ], 0.9, 1.5, 11.5, [2.2, 4.4, 4.9], size=15)
    add_bullets(slide, [
        ("Contribution: a design-space framework and a large experimental exploration (10 linkage + 8 deduplication datasets).", 0),
    ], y=4.3, h=1.4, size=16)
    add_notes(slide, "Explain that the paper combines many pipeline options and evaluates them together. Our replication focuses on one Join-family pipeline and the four static schedulers.")
    add_footer(slide)

    # 5 — Scope (Pan)
    slide = add_slide(prs, "Our Replication Scope", "Pan Haonian")
    add_bullets(slide, [
        "Focused, controlled subset: one lightweight Join-family candidate generator + four static schedulers.",
        "All schedulers receive identical candidates and weights in each configuration.",
        "Ground-truth labels simulate a perfect verifier, matching the paper's evaluation setting.",
        "Excluded: neural embeddings, learned verification, the full Blocking/Sorting space, streaming.",
        "Result: a ranked list of candidate pairs, evaluated by recall at budget B.",
    ], size=18)
    add_notes(slide, "State clearly what we did and did not replicate. The controlled setting isolates ordering quality from candidate-generation changes.")
    add_footer(slide)

    # 6 — Filtering & weighting (Pan)
    slide = add_slide(prs, "Candidate Generation and Weighting", "Pan Haonian")
    add_bullets(slide, [
        "Normalize: NFKC, case folding, whitespace compression; concatenate attributes, drop IDs.",
        "Character n-grams (3 or 5) with TF-IDF weighting over the joint corpus.",
        "Cosine similarity via an inverted index; keep the top-k positive-overlap neighbors per query.",
        "Linkage: index one side or both; deduplication: shared index, no self-pairs, canonicalize.",
        "Sparse dictionaries instead of a dense Cartesian matrix; work depends on postings visited.",
    ], size=17)
    add_notes(slide, "Walk through one formula on the whiteboard if time permits: idf and cosine. Mention that candidate recall is measured separately because it caps everything else.")
    add_footer(slide)

    # 7 — Scheduling (Yashi)
    slide = add_slide(prs, "Scheduling Strategies: EC, BFS, DFS, Hybrid", "WANG Yashi")
    add_table(slide, [
        ["Method", "Ordering rule", "Cost"],
        ["EC", "Sort all edges by weight, take budget prefix", "O(E log E)"],
        ["DFS", "Rank nodes by mean edge weight; exhaust each neighborhood", "O(E + V log V + \u03a3 d log d)"],
        ["BFS", "Same node ranking; one edge per node per round", "O(E + V log V + \u03a3 d log d)"],
        ["Hybrid", "Best edge of every node first (global sort), then node-mean order", "O(E log E)"],
    ], 0.9, 1.45, 11.5, [1.7, 6.4, 3.4], size=14)
    add_notes(slide, "Emphasize: BFS/DFS here schedule candidate neighborhoods, they are not graph traversal. Ranking is static; verification outcomes do not update it.")
    add_footer(slide)

    # 8 — Correctness (Yashi)
    slide = add_slide(prs, "Correctness Validation", "WANG Yashi")
    add_bullets(slide, [
        "29 unit tests: hand-computed orders, budget prefixes, ties, duplicate removal, sparse vs exhaustive join.",
        "AUC metric verified against the actual pinned pyJedAI implementation (40 cases, 1e-12).",
        "Executable audit: 1,888 strategy/budget cases on 100 random graphs + 3 real candidate graphs.",
        "Found a real discrepancy: paper Hybrid emits each node's best edge in global order; the pinned library emits them in node-mean order \u2014 we kept the paper's version and documented it.",
    ], size=16)
    add_notes(slide, "The Hybrid discrepancy is a strong point: we did not silently pick whichever variant looked better. Metric conventions were checked in code, not assumed from names.")
    add_footer(slide)

    # 9 — Datasets (Lin)
    slide = add_slide(prs, "Datasets and Benchmark Preparation", "LIN Zhijian")
    add_table(slide, [
        ["Dataset", "Records", "Unique true pairs", "Relation to paper"],
        ["Restaurants (D1)", "339 / 2,256", "89", "Same counts as Table 1"],
        ["Abt\u2013Buy (D2)", "1,076 / 1,076", "1,076", "Same counts as Table 1"],
        ["Cora mirror variant", "1,879", "62,891", "Different version from Table 2"],
    ], 0.9, 1.5, 11.5, [3.0, 2.6, 2.6, 3.3], size=14)
    add_bullets(slide, [
        "Inputs pinned to pyJedAI commit eb446095f921af3207bbefd570cc65e818194419; length, blob SHA, SHA-256 verified.",
        "Budgets follow the paper: B = i \u00d7 |ground truth| for i = 1..10.",
    ], y=3.6, h=1.8, size=16)
    add_notes(slide, "Explain that Cora differs from the paper's copy (1,879 records / 62,891 pairs vs 1,878 / 62,892), so we label it a mirror variant instead of pretending it matches.")
    add_footer(slide)

    # 10 — Reference audit (Lin)
    slide = add_slide(prs, "Reference Verification and Provenance", "LIN Zhijian")
    add_bullets(slide, [
        "Reference code never copied into core; used only in checksum-verified comparison scripts.",
        "Component checks: EC/BFS/DFS match the full D1/D2 sequences with aligned IDs; Cora differs by design (neighborhood endpoints).",
        "Documented deviations: vectorizer path, k-tie handling, string vs numeric IDs.",
        "Raw data stays out of version control (dataset license unresolved); acquisition script is reproducible.",
    ], size=17)
    add_notes(slide, "Provenance is a selling point: every experiment records input hashes, parameters, environment, and timing boundaries.")
    add_footer(slide)

    # 11 — Baseline results (Tao)
    d2 = baseline_recall("d2_abt_buy")
    d1 = baseline_recall("d1_restaurants")
    cora = baseline_recall("cora_large_variant")
    slide = add_slide(prs, "Fixed Baseline: Recall at Budget = |T|", "Tao Shen")
    add_table(slide, [
        ["Dataset / B", "EC", "BFS", "DFS", "Hybrid"],
        ["Restaurants / 89", f"{d1['EC']:.4f}", f"{d1['BFS']:.4f}", f"{d1['DFS']:.4f}", f"{d1['Hybrid']:.4f}"],
        ["Abt\u2013Buy / 1,076", f"{d2['EC']:.4f}", f"{d2['BFS']:.4f}", f"{d2['DFS']:.4f}", f"{d2['Hybrid']:.4f}"],
        ["Cora / 62,891", f"{cora['EC']:.4f}", f"{cora['BFS']:.4f}", f"{cora['DFS']:.4f}", f"{cora['Hybrid']:.4f}"],
    ], 1.2, 1.5, 10.9, [3.3, 1.9, 1.9, 1.9, 1.9], size=14)
    add_bullets(slide, [
        "Abt\u2013Buy: ordering clearly matters \u2014 BFS and Hybrid 84.76% vs EC 63.85% and DFS 9.94%.",
        "Restaurants: candidate recall 100% but early ordering poor (78 of 89 pairs have cosine > 0.999999).",
        "Cora: candidate recall only 16.09% \u2014 no scheduler can recover discarded pairs.",
    ], y=3.9, h=2.9, size=15)
    add_notes(slide, "Lead with Abt-Buy: it shows the scheduling effect. Then explain the two failure modes: bad ordering (D1) vs bad candidates (Cora).")
    add_footer(slide)

    # 12 — Sweep (Tao)
    slide = add_slide(prs, "42-Setting Sensitivity Sweep", "Tao Shen")
    add_picture(slide, ROOT / "results/figures/scheduling_sensitivity.png", 7.6, 4.9, x=0.35, y=1.3)
    add_bullets(slide, [
        "Grid: 3/5-grams \u00d7 k=1/5/10 \u00d7 indexing direction; 18 linkage settings + 6 dedup per dataset.",
        "Candidate generation matters: bilateral indexing lifts D2 candidate recall 98.70% \u2192 99.54%.",
        "Cora: k=1\u21925\u219210 raises candidate recall 2.08% \u2192 8.94% \u2192 16.09%; 5-grams do not remove the ceiling.",
        "Every setting reported; no label-tuned setting presented as independently validated.",
    ], x=8.15, y=1.3, w=5.0, h=5.6, size=14)
    add_notes(slide, "Each dot is one setting's mean fixed-budget PR across ten budgets. Stress that settings are correlated conditions, not independent repeats.")
    add_footer(slide)

    # 13 — Resources (Tao)
    slide = add_slide(prs, "Resource Measurements", "Tao Shen")
    add_picture(slide, ROOT / "results/figures/resource_comparison.png", 7.4, 4.9, x=0.4, y=1.35)
    add_bullets(slide, [
        "Five fresh-process trials per stage; randomized job order; output signatures verified.",
        "Candidate generation dominates: 66 ms (D1), 983 ms (D2), 8.31 s (Cora).",
        "Schedulers: 1.5\u20131.9 ms (D1), 5.1\u20138.2 ms (D2), 13.7\u201323.5 ms (Cora).",
        "Time excludes loading/startup; RSS includes full worker lifetime \u2014 the two boundaries differ.",
    ], x=8.05, y=1.4, w=5.1, h=5.4, size=14)
    add_notes(slide, "Point out that even though schedulers are fast, total preprocessing still matters, and changing the scheduler can change early recall substantially.")
    add_footer(slide)

    # 14 — Comparison & limitations (Yihui)
    slide = add_slide(prs, "Comparison with the Paper and Limitations", "Yihui Li")
    add_bullets(slide, [
        "Paper \u00a77.3: strong Join-family BFS on D2, different best ordering on D1 (per-scheduler tuning).",
        "Qualitative behavior compatible; exact numerical reproduction not claimed.",
        "Why: input versions, IDF smoothing, similarity function, tie handling, Hybrid spec, AUC integration, dependency revision.",
        "Limits: 3 datasets (Cora is a variant), perfect oracle, no statistical significance claim, one machine.",
    ], size=17)
    add_notes(slide, "Be honest and precise about what did and did not reproduce. This is a replication course: documenting deviations is part of the grade.")
    add_footer(slide)

    # 15 — Lessons & conclusion (Yihui)
    slide = add_slide(prs, "Lessons Learned and Conclusion", "Yihui Li")
    add_bullets(slide, [
        "1. Separate candidate recall from scheduling effectiveness \u2014 D1 vs Cora are opposite failures.",
        "2. Metric names do not guarantee integration conventions \u2014 check the actual code.",
        "3. Reproducibility needs pinned inputs, deterministic tie-breaking, and documented measurement boundaries.",
        "Reproduced: 120 baseline rows, 1,680 grid rows, 75 resource jobs in a fresh clean environment (max error 0.0).",
        "Code and full report: https://github.com/kelvinhh/progressive_entity_matching",
    ], size=17)
    add_notes(slide, "Close with the three lessons and the repository link. Then invite questions.")
    add_footer(slide)

    prs.save(OUT)
    print(f"Saved {OUT} with {len(prs.slides.__iter__.__self__._sldIdLst)} slides")


if __name__ == "__main__":
    main()
