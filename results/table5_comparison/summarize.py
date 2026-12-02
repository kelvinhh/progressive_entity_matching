"""Collect replay metrics and compare them with the pinned author results."""
from pathlib import Path
import argparse
import csv
import hashlib
import json

DATASETS = ("D1", "D2", "D4")
STRATEGIES = ("EC", "BFS", "DFS", "Hybrid")
JOBS = {"ec": ("EC",), "bfs-hybrid": ("BFS", "Hybrid"), "dfs": ("DFS",)}
PUBLISHED = {"top1": "BFS", "top2": "Hybrid", "top3": "EC", "top4": "DFS"}

def read(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))

def save(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

def winners(values):
    best = max(values.values())
    return {strategy for strategy, auc in values.items() if best - auc < 1e-12}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--published", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    published_hash = hashlib.sha256(args.published.read_bytes()).hexdigest()
    expected = {(r["dataset"], PUBLISHED[r["workflow"]], int(float(r["budget"]))): float(r["auc"])
                for r in read(args.published) if r["dataset"] in DATASETS and r["method"] == "join"
                and r["workflow"] in PUBLISHED}
    assert len(expected) == 120

    metrics, align, summary, measured = [], [], [], {}
    provenance = {"inputs": {}, "runs": []}
    for dataset in DATASETS:
        for workflow, strategies in JOBS.items():
            root = args.runs / dataset / workflow
            m = json.loads((root/"manifest.json").read_text())
            assert (m["benchmark"], m["workflow"]) == (dataset, workflow)
            assert m["input_files"]["author/results/PER.csv"]["sha256"] == published_hash
            for field in ("author_commit", "pyjedai_commit", "course_module_sha256"):
                assert provenance.setdefault(field, m[field]) == m[field]
            for name, entry in m["input_files"].items():
                assert provenance["inputs"].setdefault(name, entry) == entry
            provenance["runs"].append({field: m[field] for field in (
                "benchmark", "workflow", "parser_mode", "environment", "configuration", "attributes",
                "ground_truth_pairs", "candidates")})
            rows = read(root/"metrics.csv")
            assert len(rows) == 30 * len(strategies)
            for r in rows:
                if r["variant"] == "reference_author_indexing":
                    key = dataset, r["strategy"], int(r["budget"])
                    assert r["strategy"] in strategies and key not in measured
                    measured[key] = float(r["pyjedai_auc"])
                    metrics.append({"dataset": dataset, "indexing": m["configuration"]["indexing"],
                                    **{k: v for k, v in r.items() if k != "variant"}})
            if workflow == "bfs-hybrid":
                same = [r for r in read(root/"order_comparison.csv") if r["reference"] == "reference_shared_left"]
                assert {r["strategy"] for r in same} == set(strategies)
                for r in same:
                    align.append({"dataset": dataset, "strategy": r["strategy"],
                                  "candidate_count": m["candidates"]["union"],
                                  "identical_positions": r["identical_positions"],
                                  "different_truth_positions": r["different_truth_positions"],
                                  "first_different_rank": r["first_different_rank"]})

    assert measured.keys() == expected.keys()
    for dataset in DATASETS:
        budgets = sorted({b for d, _, b in expected if d == dataset})
        assert len(budgets) == 10
        row = {"dataset": dataset}
        for s in STRATEGIES:
            row[f"{s.lower()}_max_auc_gap_pp"] = 100 * max(
                abs(measured[dataset, s, b] - expected[dataset, s, b]) for b in budgets)
        row["winner_matches"] = sum(winners({s: measured[dataset,s,b] for s in STRATEGIES}) ==
                                    winners({s: expected[dataset,s,b] for s in STRATEGIES}) for b in budgets)
        row["budgets"] = len(budgets)
        summary.append(row)
    args.output.mkdir(parents=True, exist_ok=True)
    save(args.output/"metrics.csv", sorted(metrics, key=lambda r: (
        r["dataset"], STRATEGIES.index(r["strategy"]), int(r["budget"]))))
    save(args.output/"summary.csv", summary)
    save(args.output/"alignment.csv", align)
    (args.output/"manifest.json").write_text(json.dumps(provenance, indent=2) + "\n")

if __name__ == "__main__":
    main()
