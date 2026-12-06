"""Fetch and verify the public experiment inputs in a local scratch directory."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess

from run import AUTHOR_COMMIT, DATASETS, PYJEDAI_COMMIT


def get(endpoint, *arguments):
    return subprocess.check_output(["gh", "api", "-X", "GET", endpoint, *arguments], timeout=60)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    sources = (
        ("author", "JacobMaciejewski/PER-Design-Space-Exploration", AUTHOR_COMMIT,
         tuple(f"datasets/{key}/{name}.csv" for key, (names, _) in DATASETS.items() for name in names)
         + tuple(f"grid_config/join_experiments_top_{i}.json" for i in range(1, 5))
         + ("results/PER.csv", "run_workflow_setup.py")),
        ("pyjedai", "AI-team-UoA/pyJedAI", PYJEDAI_COMMIT, tuple(
            f"src/pyjedai/{name}.py" for name in
            ("datamodel", "utils", "joins", "prioritization", "evaluation"))),
    )
    jobs = []
    for prefix, repo, commit, paths in sources:
        tree_bytes = get(f"repos/{repo}/git/trees/{commit}", "-f", "recursive=1")
        tree = json.loads(tree_bytes)
        if tree.get("truncated"):
            raise RuntimeError(f"Incomplete tree: {repo}")
        (args.destination / f"{prefix}-tree.json").write_bytes(tree_bytes)
        blobs = {item["path"]: item["sha"] for item in tree["tree"] if item["type"] == "blob"}
        jobs.extend((prefix, repo, path, blobs[path]) for path in paths)

    def fetch(job):
        prefix, repo, path, blob = job
        dest = args.destination / prefix / path
        if dest.exists():
            content = dest.read_bytes()
        else:
            result = json.loads(get(f"repos/{repo}/git/blobs/{blob}"))
            content = base64.b64decode(result["content"])
        if hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest() != blob:
            raise ValueError(f"Git blob mismatch: {repo}/{path}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fetch, jobs))
    print(f"Verified {len(jobs)} pinned public files in {args.destination}")


if __name__ == "__main__":
    main()
