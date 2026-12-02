"""Compare the Abt–Buy Table 5 schedulers using upstream-generated candidates."""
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

    configurations = [json.loads(pinned("author", f"grid_config/join_experiments_top_{i}.json")
                                 .read_text())["d2"] for i in (1, 2)]
    bfs_config, hybrid_config = configurations
    assert bfs_config["algorithm"] == ["BFS"] and hybrid_config["algorithm"] == ["HB"]
    assert {k: v for k, v in bfs_config.items() if k != "algorithm"} == {
        k: v for k, v in hybrid_config.items() if k != "algorithm"}
    assert bfs_config["indexing"] == ["bilateral"]

    def setting(key):
        return bfs_config[key][0]

    driver = pinned("author", "run_workflow_setup.py").read_text()
    assert "else d1.columns.tolist()" in driver and "else d2.columns.tolist()" in driver
    assert not bfs_config.get("d1_attributes") and not bfs_config.get("d2_attributes")
    fields = dict(sep=setting("separator"), engine="python", na_filter=False, dtype=str)
    abt, buy, labels = [pd.read_csv(pinned("author", f"datasets/D2/{name}.csv"), **fields)
                        for name in ("abt", "buy", "gt")]
    truth = set(labels.itertuples(index=False, name=None))
    assert (len(abt), len(buy), len(truth), len(labels)) == (1076, 1076, 1076, 1076)
    # Authors pass all columns, including id and aggregate value.
    data = namespace["Data"](dataset_1=abt, attributes_1=abt.columns.tolist(), id_column_name_1="id",
                             dataset_2=buy, attributes_2=buy.columns.tolist(), id_column_name_2="id",
                             ground_truth=labels)
    for method in ("_store_id_mappings", "_inorder_phase_entity", "_retrieve_entity_df_id"):
        setattr(SimpleMatcher, method, namespace[method])

    stages = {}
    candidates_by_direction = {}
    for direction, model in (("inorder", data), ("reverse", namespace["reverse_data_indexing"](data))):
        adapter = SimpleMatcher(data=model, dataset_identifier="D2",
                                weighting_scheme=setting("weighting_scheme"),
                                tokenizer=setting("tokenizer"), qgram=setting("qgram"),
                                similarity_function=setting("similarity_function"),
                                number_of_nearest_neighbors=setting("number_of_nearest_neighbors"),
                                _indexing=direction)
        # Upstream searches the current directory for cached distance matrices.
        with TemporaryDirectory(prefix="pem-abt-distance-") as cache_dir, chdir(cache_dir):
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

    first, second = (candidates_by_direction[d] for d in ("inorder", "reverse"))
    canonical = {pair: max(first.get(pair, 0.0), second.get(pair, 0.0))
                 for pair in sorted(first.keys() | second.keys())}
    edges = [Candidate(*pair, score) for pair, score in canonical.items()]
    maximum_budget = 10 * len(truth)
    left_ids = {key: i for i, key in enumerate(sorted(abt["id"]))}
    right_ids = {key: i for i, key in enumerate(sorted(buy["id"]), len(left_ids))}
    reverse_left = {v: k for k, v in left_ids.items()}
    reverse_right = {v: k for k, v in right_ids.items()}
    strategies = {"BFS": "BFS", "Hybrid": "HB"}
    orders = {}
    for strategy, name in strategies.items():
        adapter = SimpleMatcher(_budget=maximum_budget, _emit_all_tps_stop=False,
                                _algorithm=name, scheduler=None)
        for direction, (model, pairs) in stages.items():
            adapter._indexing = direction
            adapter.data = model
            adapter.pairs = pairs
            namespace["_schedule_candidates"](adapter)
        namespace["_gather_top_pairs"](adapter)
        orders["upstream_bilateral", strategy] = [
            Candidate(str(a), str(b), float(score)) for score, a, b in adapter.pairs]

        upstream = namespace["DatasetScheduler"](budget=maximum_budget)
        for edge in edges:
            upstream._insert_entity_neighbor(left_ids[edge.left], right_ids[edge.right], edge.score)
        upstream._sort_neighborhoods_by_avg_weight()
        orders["upstream_abt_neighborhood", strategy] = [
            Candidate(reverse_left[a], reverse_right[b], score)
            for score, a, b in upstream._emit_pairs(name, data)]
        orders["course_abt_neighborhood", strategy] = schedule(edges, strategy, maximum_budget)

    published = {}
    with pinned("author", "results/PER.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row["dataset"] == "D2" and row["method"] == "join" and row["workflow"] in ("top1", "top2"):
                key = ("BFS" if row["workflow"] == "top1" else "Hybrid", int(float(row["budget"])))
                assert key not in published
                published[key] = row
    assert len(published) == 20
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
            if variant == "upstream_bilateral":
                delta = abs(upstream_auc - float(published[strategy, budget]["auc"]))
                largest_published_auc_delta[strategy] = max(largest_published_auc_delta[strategy], delta)
            metrics.append({"variant": variant, "strategy": strategy, **measures})

    order_comparison = []
    for ref, other in (("upstream_bilateral", "course_abt_neighborhood"),
                       ("upstream_abt_neighborhood", "course_abt_neighborhood"),
                       ("upstream_bilateral", "upstream_abt_neighborhood")):
        for strategy in strategies:
            a = [edge.pair for edge in orders[ref, strategy]]
            b = [edge.pair for edge in orders[other, strategy]]
            order_comparison.append({"reference": ref, "compared": other, "strategy": strategy,
                                     "identical_positions": sum(x == y for x, y in zip(a, b)),
                                     "first_different_rank": next(
                                         (i for i, (x, y) in enumerate(zip(a, b), 1) if x != y), None)})

    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "metrics.csv", metrics)
    write_csv(args.output / "order_comparison.csv", order_comparison)
    result = {
        "author_commit": AUTHOR_COMMIT, "pyjedai_commit": PYJEDAI_COMMIT,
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
        "attributes": {"abt": abt.columns.tolist(), "buy": buy.columns.tolist()},
        "ground_truth_pairs": len(truth),
        "candidates": {"inorder": len(first), "reverse": len(second), "union": len(edges),
                       "overlap": len(first.keys() & second.keys()),
                       "maximum_shared_score_difference": max(
                           abs(first[p] - second[p]) for p in first.keys() & second.keys()),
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
