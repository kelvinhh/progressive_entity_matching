#!/usr/bin/env python3
"""Diagnostics that separate candidate-set limits from scheduling quality.

For each benchmark this script reports, without touching the paper's
`B = i * |GT|` protocol:

* candidate-set composition (pairs, true pairs, candidate recall);
* how well the similarity score alone separates true from false candidates
  (rank AUC, score quantiles, per-query rank of the true match);
* early-scheduling recall at budgets scaled to the number of candidates, which
  is the only regime where ordering can still change the outcome;
* text redundancy, the quantity behind the "sparse records / repeated values"
  explanation for the restaurant dataset.

Outputs are descriptive. No parameter is selected from these numbers.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pem.candidates import generate_candidates
from pem.data import read_records, read_truth
from pem.evaluation import evaluate
from pem.scheduling import STRATEGIES, schedule

FRACTIONS = (0.01, 0.05, 0.10, 0.25, 0.50, 1.00)


def rank_auc(positive: list[float], negative: list[float]) -> float | None:
    """Probability that a random positive pair scores above a random negative one.

    Ties contribute 0.5, so the value is the Mann-Whitney statistic over
    mid-ranks. 0.5 means the score carries no ordering information.
    """
    if not positive or not negative:
        return None
    combined = sorted([(s, 1) for s in positive] + [(s, 0) for s in negative])
    ranks, index = {}, 0
    while index < len(combined):
        stop = index
        while stop + 1 < len(combined) and combined[stop + 1][0] == combined[index][0]:
            stop += 1
        midrank = (index + stop) / 2 + 1
        for position in range(index, stop + 1):
            ranks[position] = midrank
        index = stop + 1
    positive_rank_sum = sum(ranks[i] for i, (_, label) in enumerate(combined) if label)
    count = len(positive)
    u_statistic = positive_rank_sum - count * (count + 1) / 2
    return u_statistic / (count * len(negative))


def text_profile(records: list) -> dict:
    texts = [record.text for record in records]
    counts = Counter(texts)
    duplicated = sum(count for text, count in counts.items() if count > 1)
    return {"records": len(records), "distinct_texts": len(counts),
            "records_sharing_text": duplicated,
            "records_sharing_text_fraction": round(duplicated / len(records), 4),
            "mean_words": round(statistics.fmean(len(t.split()) for t in texts), 2),
            "max_repeat": max(counts.values())}


def per_query_rank(candidates: list, truth: set) -> dict:
    """Rank of the true match inside its own neighbourhood, sorted by score."""
    grouped = defaultdict(list)
    for edge in candidates:
        grouped[edge.left].append(edge)
    ranks = []
    for edges in grouped.values():
        edges.sort(key=lambda e: (-e.score, e.right))
        for position, edge in enumerate(edges, 1):
            if edge.pair in truth:
                ranks.append(position)
                break
    if not ranks:
        return {"queries_with_true_match": 0}
    return {"queries_with_true_match": len(ranks), "median_rank": statistics.median(ranks),
            "mean_rank": round(statistics.fmean(ranks), 2),
            "share_rank_one": round(sum(r == 1 for r in ranks) / len(ranks), 4),
            "max_rank": max(ranks)}


def query_profile(candidates: list, truth: set) -> dict:
    """Compare node-level score aggregates for queries with and without a match.

    BFS/DFS/Hybrid order nodes by their mean neighbourhood score, so a systematic
    gap between these two groups explains why those strategies miss matches that
    are individually ranked first.
    """
    grouped = defaultdict(list)
    for edge in candidates:
        grouped[edge.left].append(edge)

    def stats(groups):
        if not groups:
            return None
        means = [statistics.fmean(edge.score for edge in group) for group in groups]
        maxima = [max(edge.score for edge in group) for group in groups]
        return {"queries": len(groups), "median_node_mean": round(statistics.median(means), 4),
                "median_node_max": round(statistics.median(maxima), 4)}

    matched, unmatched = [], []
    for group in grouped.values():
        (matched if any(edge.pair in truth for edge in group) else unmatched).append(group)
    return {"with_true_match": stats(matched), "without_true_match": stats(unmatched)}


def quantiles(values: list[float]) -> dict | None:
    if not values:
        return None
    ordered = sorted(values)

    def pick(share):
        return ordered[min(len(ordered) - 1, int(share * len(ordered)))]

    return {"count": len(ordered), "min": round(ordered[0], 4), "median": round(statistics.median(ordered), 4),
            "p90": round(pick(0.9), 4), "max": round(ordered[-1], 4)}


def duplication_sets(records: list) -> set:
    counts = Counter(record.text for record in records)
    return {record.id for record in records if counts[record.text] > 1}


def top_budget_composition(candidates: list, truth: set, budget: int,
                           repeated_left: set, repeated_right: set) -> dict:
    """Who occupies the score-ordered prefix that a budget of |GT| can inspect."""
    ranked = sorted(candidates, key=lambda edge: (-edge.score, edge.left, edge.right))
    top = ranked[:budget]

    def crowded(edge):
        return edge.left in repeated_left or edge.right in repeated_right

    return {"budget": budget, "candidates": len(top),
            "true_pairs": sum(edge.pair in truth for edge in top),
            "retained_true_pairs": sum(edge.pair in truth for edge in candidates),
            "score_at_cutoff": round(top[-1].score, 4) if top else None,
            "saturated_at_one_fraction": round(sum(edge.score > 1 - 1e-6 for edge in top) / len(top), 4)
            if top else 0.0,
            "candidates_at_or_above_cutoff": sum(edge.score >= top[-1].score for edge in candidates) if top else 0,
            "involving_repeated_text_fraction": round(sum(map(crowded, top)) / len(top), 4) if top else 0.0,
            "base_rate_involving_repeated_text": round(sum(map(crowded, candidates)) / len(candidates), 4)
            if candidates else 0.0}


def analyse(config_path: Path) -> dict:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    base = config_path.parent

    def records(spec):
        return read_records((base / spec["path"]).resolve(), spec["id_column"],
                            spec["text_columns"], spec.get("delimiter", ","))

    mode = config["mode"]
    left = records(config["left"])
    right = records(config["right"]) if mode == "linkage" else None
    candidates = generate_candidates(left, right, **config["candidates"])
    truth = read_truth((base / config["ground_truth"]).resolve(), {r.id for r in left},
                       {r.id for r in (right if right is not None else left)}, mode)
    pairs = {edge.pair for edge in candidates}
    retained = truth & pairs
    true_scores = [edge.score for edge in candidates if edge.pair in truth]
    false_scores = [edge.score for edge in candidates if edge.pair not in truth]

    budgets = sorted({max(1, round(fraction * len(candidates))) for fraction in FRACTIONS}
                     | {len(truth)})
    order = {strategy: schedule(candidates, strategy, None, mode=mode,
                                partition=config.get("partition", "left"))
             for strategy in STRATEGIES}
    curves = {strategy: {budget: evaluate(order[strategy], truth, min(budget, len(order[strategy])))
                         for budget in budgets}
              for strategy in STRATEGIES}

    return {
        "dataset": config["name"], "mode": mode,
        "records": {"left": len(left), "right": None if right is None else len(right)},
        "candidates": len(candidates), "ground_truth_pairs": len(truth),
        "retained_true_pairs": len(retained),
        "candidate_recall": round(len(retained) / len(truth), 6),
        "missing_true_pairs": len(truth) - len(retained),
        "score_separation": {
            "rank_auc": None if (auc := rank_auc(true_scores, false_scores)) is None else round(auc, 4),
            "true_pairs": quantiles(true_scores), "false_pairs": quantiles(false_scores)},
        "per_query_rank": per_query_rank(candidates, truth),
        "query_profile": query_profile(candidates, truth),
        "top_budget_composition": top_budget_composition(
            candidates, truth, len(truth),
            duplication_sets(left), duplication_sets(right if right is not None else left)),
        "text_profile": {"left": text_profile(left),
                         "right": None if right is None else text_profile(right)},
        "budgets_scaled_to_candidates": [
            {"budget": budget, "share_of_candidates": round(budget / len(candidates), 4),
             **{strategy: {"recall": round(curves[strategy][budget]["recall"], 4),
                           "comparisons": curves[strategy][budget]["comparisons"]}
                for strategy in STRATEGIES},
             "ceiling_recall_of_candidate_set": round(
                 min(len(retained), budget) / len(retained), 4) if retained else 0.0}
            for budget in budgets],
    }


def render(results: list[dict]) -> str:
    lines = ["# Ranking diagnostics", "",
             "Descriptive measurements produced by `scripts/diagnose_ranking.py` on the",
             "prepared benchmarks. They explain the failure modes of the fixed baseline;",
             "no configuration is selected from them.", ""]
    for entry in results:
        lines += [f"## {entry['dataset']}", "",
                  f"- Records: {entry['records']['left']} left / {entry['records']['right']} right",
                  f"- Candidates: {entry['candidates']}; ground-truth pairs: {entry['ground_truth_pairs']}",
                  f"- Retained true pairs: {entry['retained_true_pairs']} "
                  f"(candidate recall {entry['candidate_recall']:.4f}; missing {entry['missing_true_pairs']})"]
        separation = entry["score_separation"]
        lines.append(f"- Score rank AUC (true vs false candidate): {separation['rank_auc']}")
        if separation["true_pairs"]:
            lines.append(f"  - true-pair scores: median {separation['true_pairs']['median']}, "
                         f"p90 {separation['true_pairs']['p90']}, max {separation['true_pairs']['max']}")
        lines.append(f"  - false-pair scores: median {separation['false_pairs']['median']}, "
                     f"p90 {separation['false_pairs']['p90']}, max {separation['false_pairs']['max']}")
        query = entry["per_query_rank"]
        if query.get("queries_with_true_match"):
            lines.append(f"- Within-neighbourhood rank of the true match: median {query['median_rank']}, "
                         f"mean {query['mean_rank']}, rank 1 in {query['share_rank_one']:.1%} of queries")
        profile = entry["query_profile"]
        if profile["with_true_match"] and profile["without_true_match"]:
            lines.append(f"- Node score aggregates: queries with a true match have median mean score "
                         f"{profile['with_true_match']['median_node_mean']} and median best score "
                         f"{profile['with_true_match']['median_node_max']}; queries without one have "
                         f"{profile['without_true_match']['median_node_mean']} and "
                         f"{profile['without_true_match']['median_node_max']}")
        top = entry["top_budget_composition"]
        lines.append(f"- Score-ordered prefix of |GT| = {top['budget']} comparisons contains "
                     f"{top['true_pairs']} of {top['retained_true_pairs']} retained true pairs; "
                     f"cutoff score {top['score_at_cutoff']}, reached by "
                     f"{top['candidates_at_or_above_cutoff']} candidates; "
                     f"{top['saturated_at_one_fraction']:.1%} of the prefix scores above 0.999999; "
                     f"{top['involving_repeated_text_fraction']:.1%} of its candidates involve a record whose text "
                     f"is not unique (base rate {top['base_rate_involving_repeated_text']:.1%})")
        for side in ("left", "right"):
            profile = entry["text_profile"][side]
            if profile:
                lines.append(f"- {side.title()} text: {profile['distinct_texts']}/{profile['records']} distinct, "
                             f"{profile['records_sharing_text_fraction']:.1%} share their text with another record, "
                             f"mean {profile['mean_words']} words, largest repeat {profile['max_repeat']}")
        lines += ["", "| Budget | Share of candidates | EC | BFS | DFS | Hybrid |",
                  "| ---: | ---: | ---: | ---: | ---: | ---: |"]
        for row in entry["budgets_scaled_to_candidates"]:
            lines.append(f"| {row['budget']} | {row['share_of_candidates']:.0%} | "
                         + " | ".join(f"{row[s]['recall']:.4f}" for s in STRATEGIES) + " |")
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--configs", nargs="*", type=Path,
                        help="Benchmark configs; defaults to every configs/benchmarks/*.json")
    parser.add_argument("--output", type=Path, default=ROOT / "results/ranking_diagnostics")
    args = parser.parse_args()
    configs = args.configs or sorted((ROOT / "configs/benchmarks").glob("*.json"))
    results = []
    for config_path in configs:
        entry = analyse(config_path)
        results.append(entry)
        print(f"{entry['dataset']}: {entry['candidates']} candidates, "
              f"rank AUC {entry['score_separation']['rank_auc']}", flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.with_suffix(".json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    args.output.with_suffix(".md").write_text(render(results), encoding="utf-8")
    print(f"Saved {args.output.with_suffix('.md')} and {args.output.with_suffix('.json')}")


if __name__ == "__main__":
    main()
