# Progressive Entity Matching

DSC-5003 Track 2 research paper replication. This project implements a sparse
character n-gram TF-IDF join and the EC, BFS, DFS, and Hybrid schedulers to study
how early true matches are found under a limited comparison budget.

## Quick start

The core implementation, tests, and benchmark runner require **Python 3.9+**
and use the standard library. Run from the repository root.

```sh
git clone https://github.com/kelvinhh/progressive_entity_matching.git
cd progressive_entity_matching
PYTHONPATH=src python3 -m unittest discover -s tests -v
python3 scripts/run_experiment.py --config configs/demo_linkage.json --output outputs/demo_linkage
python3 scripts/run_experiment.py --config configs/demo_deduplication.json --output outputs/demo_deduplication
```

The demos use the checked-in synthetic fixtures, so they run offline. Each run
writes metrics, recall curves, comparison rankings, and its configuration and
provenance to the output directory. On Windows PowerShell, use `python` and set
`$env:PYTHONPATH = "src"` before running the tests.

## Repository structure

| Path | Contents |
| --- | --- |
| `src/pem/` | Record loading, candidate generation, scheduling, and evaluation |
| `tests/` | Unit and pipeline tests |
| `configs/` | Dataset settings, source checksums, and the evaluation protocol |
| [`data/`](data/README.md) | Synthetic fixtures, data format, and benchmark acquisition |
| `scripts/` | Data preparation, experiment runners, verification, and plotting |
| [`results/`](results/README.md) | Baseline, sensitivity, resource measurements, and replay results |
| `docs/` | [Replication audit](docs/replication_audit.md) and [workflow comparison](docs/workflow_comparison.svg) |
| [`references/`](references/README.md) | Original paper and upstream source locations |

## Reproduce the benchmarks

Obtain and prepare the three real benchmarks with the command below. Downloads
are pinned to a specific pyJedAI revision and checked against their SHA-256 and
Git blob hashes. Subsequent runs of the data preparation script can use the
local cache offline. See [dataset sources and usage terms](data/README.md).

```sh
python3 scripts/prepare_benchmarks.py --download
```

For a clean-environment check of the reference metric and all 120 fixed-baseline
quality rows, run the first verification command. The `--full` run also repeats
the 42-setting sweep and 75 isolated resource trials. It compares quality metrics
and output signatures. Wall time and peak memory are host-dependent.

```sh
python3 scripts/verify_reproduction.py
python3 scripts/verify_reproduction.py --full
```

To regenerate the baseline and evaluation artifacts directly, run the commands
below. The sweep and profiling use the checked-in
[evaluation protocol](configs/experiment_protocol.json).

```sh
for dataset in d1_restaurants d2_abt_buy cora_large_variant; do
    python3 scripts/run_experiment.py --config "configs/benchmarks/${dataset}.json" --output "outputs/benchmarks/${dataset}"
done
python3 scripts/summarize_benchmarks.py
python3 scripts/run_sweep.py
python3 scripts/benchmark_resources.py
```

Figure generation uses Python 3.12 and the pinned plotting dependencies. From
the repository root, with [uv](https://docs.astral.sh/uv/) installed, run:

```sh
uv venv .venv_plot --python 3.12
uv pip install --python .venv_plot/bin/python -r requirements_plotting.txt
.venv_plot/bin/python scripts/plot_results.py
python3 scripts/summarize_stage2.py
```

The [three-dataset Table 5 replay](results/table5_comparison/README.md) has
separate inputs, dependencies, and commands for the published Join workflows.

## Results and scope

- [Fixed baseline](results/first_real_data_baseline.md), [sensitivity and resource analysis](results/stage2_analysis.md), and [ranking diagnostics](results/ranking_diagnostics.md).
- [Full verification record](results/full_reproduction_verification.json) and [Table 5 comparison](results/table5_comparison/summary.csv).

In the fixed baseline and sensitivity grid, all four schedulers share the same
weighted candidate graph within each setting. Labels are used only to evaluate
rankings. The runner reports Recall@B, fixed-budget progressive recall, and a
separate pyJedAI-compatible AUC. The Cora benchmark is a documented mirror
variant. The [replication audit](docs/replication_audit.md) explains differences
in candidate generation, Hybrid scheduling, metrics, and original settings.

## Attribution

Jakub Maciejewski, Konstantinos Nikoletos, George Papadakis, and Yannis
Velegrakis. **Progressive Entity Matching: A Design Space Exploration.**
*Proceedings of the ACM on Management of Data*, 3(1), Article 65 (SIGMOD 2025).
[Paper](https://doi.org/10.1145/3709715) ·
[Authors' artifact](https://github.com/JacobMaciejewski/PER-Design-Space-Exploration) ·
[Pinned pyJedAI reference](https://github.com/AI-team-UoA/pyJedAI/tree/eb446095f921af3207bbefd570cc65e818194419).
