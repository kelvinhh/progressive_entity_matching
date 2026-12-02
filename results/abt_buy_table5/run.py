"""Replay the Table 5 Join workflows using upstream-generated candidates."""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
from abc import ABC, abstractmethod
from collections import defaultdict
from contextlib import chdir
from pathlib import Path
from queue import PriorityQueue
from tempfile import TemporaryDirectory
from time import time
from types import SimpleNamespace

import networkx
import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import pairwise_distances
from tqdm import tqdm


AUTHOR_COMMIT = "09eeb4a27dacf41eb6db11d9ae898b4ac3e17bbd"
PYJEDAI_COMMIT = "eb446095f921af3207bbefd570cc65e818194419"
DATASETS = {
    "D1": (("rest1", "rest2", "gt"), (339, 2256, 89)),
    "D2": (("abt", "buy", "gt"), (1076, 1076, 1076)),
    "D4": (("dblp", "acm", "gt"), (2616, 2294, 2224)),
}
WORKFLOWS = {"bfs-hybrid": ((1, "BFS", "BFS"), (2, "Hybrid", "HB")),
             "ec": ((3, "EC", "TOP"),), "dfs": ((4, "DFS", "DFS"),)}


def execute(tree, names, namespace):
    nodes = {node.name: node for node in tree.body if isinstance(
        node, (ast.ClassDef, ast.FunctionDef))}
    module = ast.Module(
        body=[ast.ImportFrom(module="__future__", names=[ast.alias("annotations")], level=0)]
        + [nodes[name] for name in names], type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), "<pinned pyJedAI>", "exec"), namespace)


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True, help="Pinned archive files and their trees")
    parser.add_argument("--project", type=Path, required=True, help="Course repository checkout")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--benchmark", choices=DATASETS, default="D2")
    parser.add_argument("--workflow", choices=WORKFLOWS, default="bfs-hybrid")
    args = parser.parse_args()
    sys.path.insert(0, str(args.project.resolve() / "src"))
    from pem.candidates import Candidate
    from pem.evaluation import evaluate
    from pem.scheduling import schedule

    provenance = {}
    trees = {name: {e["path"]: e["sha"] for e in json.loads(
        (args.inputs / f"{name}-tree.json").read_text())["tree"] if e["type"] == "blob"}
        for name in ("author", "pyjedai")}

    def pinned(repo, path):
        source = args.inputs / repo / path
        content = source.read_bytes()
        git_blob = hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
        if git_blob != trees[repo][path]:
            raise ValueError(f"Git blob mismatch: {repo}/{path}")
        provenance[f"{repo}/{path}"] = {
            "git_blob": git_blob, "sha256": hashlib.sha256(content).hexdigest()}
        return source

    def upstream_tree(name):
        return ast.parse(pinned("pyjedai", f"src/pyjedai/{name}.py").read_bytes())

    # Load the original classes and methods without importing unrelated matchers.
    namespace = {key: globals()[key] for key in (
        "ABC", "abstractmethod", "defaultdict", "PriorityQueue", "pd", "np", "networkx",
        "tqdm", "time", "math", "TfidfVectorizer", "pairwise_distances", "json", "os")}
    execute(upstream_tree("datamodel"), ["PYJEDAIFeature", "Data"], namespace)
    execute(upstream_tree("utils"), [
        "FrequencyEvaluator", "EntityScheduler", "DatasetScheduler", "reverse_data_indexing"],
        namespace)
    execute(upstream_tree("joins"), ["AbstractJoin", "TopKJoin", "PETopKJoin"], namespace)
    for cls_name, method_names in (
        ("ProgressiveMatching", ["_store_id_mappings", "_schedule_candidates",
                                 "_inorder_phase_entity", "_retrieve_entity_df_id",
                                 "_gather_top_pairs"]),
        ("TopKJoinPM", ["initialize_vectorizer", "neighborhoods_to_pairs"]),
    ):
        cls = next(node for node in upstream_tree("prioritization").body
                   if isinstance(node, ast.ClassDef) and node.name == cls_name)
        execute(ast.Module(body=cls.body, type_ignores=[]), method_names, namespace)
    cls = next(node for node in upstream_tree("evaluation").body
               if isinstance(node, ast.ClassDef) and node.name == "Evaluation")
    execute(ast.Module(body=cls.body, type_ignores=[]), ["_generate_auc_data"], namespace)

    workflows = WORKFLOWS[args.workflow]
    configurations = [json.loads(pinned("author", f"grid_config/join_experiments_top_{i}.json")
                                 .read_text())[args.benchmark.lower()] for i, _, _ in workflows]
    config = configurations[0]
    settings = {key: value for key, value in config.items() if key != "algorithm"}
    for candidate_config, (_, _, algorithm) in zip(configurations, workflows):
        assert candidate_config["algorithm"] == [algorithm]
        assert {key: value for key, value in candidate_config.items() if key != "algorithm"} == settings

    def setting(key):
        return config[key][0]

    driver = pinned("author", "run_workflow_setup.py").read_text()
    assert "else d1.columns.tolist()" in driver and "else d2.columns.tolist()" in driver
    assert not config.get("d1_attributes") and not config.get("d2_attributes")
    fields = dict(sep=setting("separator"), engine="python", na_filter=False, dtype=str)
    filenames, counts = DATASETS[args.benchmark]
    if args.benchmark == "D4":
        # The published percent-separated files contain literal double quotes.
        fields["quoting"] = csv.QUOTE_NONE
    left, right, labels = [pd.read_csv(pinned("author", f"datasets/{args.benchmark}/{name}.csv"), **fields)
                           for name in filenames]
    truth = set(labels.itertuples(index=False, name=None))
    assert (len(left), len(right), len(truth)) == counts and len(labels) == len(truth)
    assert len(set(left["id"])) == len(left) and len(set(right["id"])) == len(right)
    assert {a for a, _ in truth} <= set(left["id"]) and {b for _, b in truth} <= set(right["id"])
    # Authors pass all columns, including id and aggregate value.
    data = namespace["Data"](dataset_1=left, attributes_1=left.columns.tolist(), id_column_name_1="id",
                             dataset_2=right, attributes_2=right.columns.tolist(), id_column_name_2="id",
                             ground_truth=labels)
    for method in ("_store_id_mappings", "_inorder_phase_entity", "_retrieve_entity_df_id"):
        setattr(SimpleMatcher, method, namespace[method])

    stages = {}
    candidates_by_direction = {}
    models = {"inorder": data, "reverse": namespace["reverse_data_indexing"](data)}
    directions = list(models) if setting("indexing") == "bilateral" else [setting("indexing")]
    for direction in directions:
        model = models[direction]
        adapter = SimpleMatcher(data=model, dataset_identifier=args.benchmark,
                                weighting_scheme=setting("weighting_scheme"),
                                tokenizer=setting("tokenizer"), qgram=setting("qgram"),
                                similarity_function=setting("similarity_function"),
                                number_of_nearest_neighbors=setting("number_of_nearest_neighbors"),
                                _indexing=direction)
        # Upstream searches the current directory for cached distance matrices.
        with TemporaryDirectory(prefix="pem-table5-distance-") as cache_dir, chdir(cache_dir):
            vectorizer = namespace["initialize_vectorizer"](adapter)
        join = namespace["PETopKJoin"](K=adapter.number_of_nearest_neighbors,
                                        metric=adapter.similarity_function,
                                        tokenization=adapter.tokenizer, qgrams=adapter.qgram)
        join.fit(data=model, reverse_order=True, attributes_1=model.attributes_1,
                 attributes_2=model.attributes_2, vectorizer=vectorizer,
                 store_neighborhoods=True, tqdm_disable=True)
        pairs = namespace["neighborhoods_to_pairs"](adapter, join.neighborhoods, strict_top_k=True)
        stages[direction] = (model, pairs)
        mapped = {}
        for score, source, target in pairs:
            first = model._gt_to_ids_reversed_1[source]
            second = model._gt_to_ids_reversed_2[target]
            pair = (first, second) if direction == "inorder" else (second, first)
            assert pair not in mapped and math.isfinite(score) and 0 <= score <= 1
            mapped[pair] = float(score)
        candidates_by_direction[direction] = mapped
        print(f"Upstream {direction}: {len(mapped)} candidate pairs", flush=True)

    first, second = (candidates_by_direction.get(d, {}) for d in ("inorder", "reverse"))
    canonical = {pair: max(first.get(pair, 0.0), second.get(pair, 0.0))
                 for pair in sorted(first.keys() | second.keys())}
    edges = [Candidate(*pair, score) for pair, score in canonical.items()]
    maximum_budget = 10 * len(truth)
    ordering_budget = max(len(edges), maximum_budget)
    left_ids = {key: i for i, key in enumerate(sorted(left["id"]))}
    right_ids = {key: i for i, key in enumerate(sorted(right["id"]), len(left_ids))}
    reverse_left = {v: k for k, v in left_ids.items()}
    reverse_right = {v: k for k, v in right_ids.items()}
    strategies = {strategy: algorithm for _, strategy, algorithm in workflows}
    orders = {}
    for strategy, name in strategies.items():
        adapter = SimpleMatcher(_budget=ordering_budget, _emit_all_tps_stop=False,
                                _algorithm=name, scheduler=None)
        for direction, (model, pairs) in stages.items():
            adapter._indexing = direction
            adapter.data = model
            adapter.pairs = pairs
            namespace["_schedule_candidates"](adapter)
        namespace["_gather_top_pairs"](adapter)
        orders["reference_author_indexing", strategy] = [
            Candidate(str(a), str(b), float(score)) for score, a, b in adapter.pairs]

        upstream = namespace["DatasetScheduler"](budget=ordering_budget, global_top=name == "TOP")
        for edge in edges:
            upstream._insert_entity_neighbor(left_ids[edge.left], right_ids[edge.right], edge.score)
        upstream._sort_neighborhoods_by_avg_weight()
        orders["reference_shared_left", strategy] = [
            Candidate(reverse_left[a], reverse_right[b], score)
            for score, a, b in upstream._emit_pairs(name, data)]
        orders["course_shared_left", strategy] = schedule(edges, strategy, ordering_budget)

    published = {}
    published_workflows = {f"top{idx}": strategy for idx, strategy, _ in workflows}
    with pinned("author", "results/PER.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if (row["dataset"] == args.benchmark and row["method"] == "join"
                    and row["workflow"] in published_workflows):
                key = (published_workflows[row["workflow"]], int(float(row["budget"])))
                assert key not in published
                published[key] = row
    assert len(published) == 10 * len(workflows)
    metrics = []
    largest_published_auc_delta = {strategy: 0.0 for strategy in strategies}
    for (variant, strategy), order in orders.items():
        assert len(order) == len(canonical) == len({edge.pair for edge in order})
        assert {edge.pair for edge in order} == canonical.keys()
        for budget in range(len(truth), maximum_budget + 1, len(truth)):
            measures = evaluate(order, truth, budget)
            prefix = order[:budget]
            positives = [i for i, edge in enumerate(prefix) if edge.pair in truth]
            _, upstream_auc = namespace["_generate_auc_data"](
                SimpleNamespace(data=SimpleNamespace(ground_truth=truth)), len(prefix), positives)
            assert abs(measures["pyjedai_auc"] - upstream_auc) < 1e-12
            if variant == "reference_author_indexing":
                delta = abs(upstream_auc - float(published[strategy, budget]["auc"]))
                largest_published_auc_delta[strategy] = max(largest_published_auc_delta[strategy], delta)
            metrics.append({"variant": variant, "strategy": strategy, **measures})

    order_comparison = []
    for ref, other in (("reference_author_indexing", "course_shared_left"),
                       ("reference_shared_left", "course_shared_left"),
                       ("reference_author_indexing", "reference_shared_left")):
        for strategy in strategies:
            a = [edge.pair for edge in orders[ref, strategy]]
            b = [edge.pair for edge in orders[other, strategy]]
            order_comparison.append({"reference": ref, "compared": other, "strategy": strategy,
                                     "identical_positions": sum(x == y for x, y in zip(a, b)),
                                     "different_truth_positions": sum((x in truth) != (y in truth) for x, y in zip(a, b)),
                                     "first_different_rank": next(
                                         (i for i, (x, y) in enumerate(zip(a, b), 1) if x != y), None)})

    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "metrics.csv", metrics)
    write_csv(args.output / "order_comparison.csv", order_comparison)
    result = {
        "author_commit": AUTHOR_COMMIT, "pyjedai_commit": PYJEDAI_COMMIT,
        "benchmark": args.benchmark, "workflow": args.workflow,
        "parser_mode": "percent delimiter, literal double quotes" if args.benchmark == "D4" else "author parser",
        "course_git_head": subprocess.check_output(
            ["git", "-C", str(args.project), "rev-parse", "HEAD"], text=True).strip(),
        "course_module_sha256": {name: hashlib.sha256(
            (args.project / "src" / "pem" / name).read_bytes()).hexdigest()
            for name in ("candidates.py", "evaluation.py", "scheduling.py")},
        "environment": {"python": platform.python_version(), "pandas": pd.__version__,
                        "scikit_learn": sklearn.__version__, "scipy": scipy.__version__,
                        "numpy": np.__version__, "networkx": networkx.__version__},
        "configuration": {key: setting(key) for key in (
            "weighting_scheme", "tokenizer", "qgram", "similarity_function",
            "number_of_nearest_neighbors", "indexing")},
        "attributes": {"left": left.columns.tolist(), "right": right.columns.tolist()},
        "ground_truth_pairs": len(truth),
        "candidates": {"inorder": len(first), "reverse": len(second), "union": len(edges),
                       "overlap": len(first.keys() & second.keys()),
                       "maximum_shared_score_difference": max(
                           (abs(first[p] - second[p]) for p in first.keys() & second.keys()), default=0.0),
                       "true_candidates": len(canonical.keys() & truth),
                       "candidate_recall": len(canonical.keys() & truth) / len(truth),
                       "canonical_ordered_graph_sha256": hashlib.sha256(json.dumps(
                           [(e.left, e.right, e.score) for e in edges],
                           separators=(",", ":")).encode()).hexdigest()},
        "metric": "Both local PR columns are supplied. Published AUC is compared only with pyjedai_auc.",
        "maximum_absolute_legacy_auc_delta_vs_published": largest_published_auc_delta,
        "historical_runtime": "Original pyJedAI and dependency versions are unknown.",
        "input_files": provenance,
    }
    (args.output / "manifest.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["candidates"], indent=2), flush=True)


class SimpleMatcher(SimpleNamespace):
    """State for running the original Join and scheduling methods in isolation."""


if __name__ == "__main__":
    main()
