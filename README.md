# Progressive Entity Matching

A research paper replication project for **DSC-5003, Track 2**.

This project studies how to prioritize candidate record pairs so that true matches are discovered early under a limited comparison budget.

> **Status:** The focused replication includes a 42-setting sweep, 75 isolated resource measurements, a full clean-environment rerun, a [three-dataset Table 5 replay](results/table5_comparison/README.md), and an English technical report. Team information is filled in; the contribution wording, the 8–10 minute video, and final human review remain pending. Exact published-number reproduction is not claimed.

## Paper

**Progressive Entity Matching: A Design Space Exploration**  
Jakub Maciejewski, Konstantinos Nikoletos, George Papadakis, and Yannis Velegrakis.  
*Proceedings of the ACM on Management of Data*, 3(1), Article 65 (SIGMOD 2025).

- [Paper and DOI](https://doi.org/10.1145/3709715)
- [Authors' implementation](https://github.com/JacobMaciejewski/PER-Design-Space-Exploration)

This is an independent course replication project and is not the authors' official repository.

## Motivation

Entity matching identifies records that refer to the same real-world entity, such as two product listings or two bibliographic entries. Comparing every possible pair can be expensive. Progressive entity matching prioritizes promising pairs and produces partial results as comparisons proceed.

The main question is: **How many true matches can we discover before the comparison budget runs out?**

The paper organizes this process into four stages:

1. **Filtering:** Generate a manageable set of candidate pairs.
2. **Weighting:** Assign similarity scores to the candidates.
3. **Scheduling:** Order the candidates to prioritize likely matches.
4. **Matching:** Verify pairs in the scheduled order.

Here, progressive processing means returning results while processing an existing dataset; it does not inherently imply streaming data ingestion.

## Replication Scope

We reproduce a focused subset of the paper rather than its entire experimental design space.

- Generate candidates using a sparse character n-gram TF-IDF cosine top-k join.
- Independently implement the paper's **EC, BFS, DFS, and Hybrid** scheduling strategies.
- Evaluate scheduling strategies on the same candidate pairs and weights for a controlled comparison.
- Use a small selection of labeled entity matching datasets.
- Measure matching effectiveness across comparison budgets, together with preprocessing and scheduling costs.
- Document implementation choices, deviations from the paper, and limitations.

The implementation supports both cross-table linkage and single-table deduplication. See [implementation decisions and remaining work](docs/implementation_plan.md) for exact conventions, deviations, and benchmark plans. Any extension beyond the original methods will be identified separately from the replication.

The paper's BFS and DFS strategies schedule candidate neighborhoods; they should not be interpreted as ordinary graph traversal algorithms.

## Workflow Comparison and Module-by-Module Differences

The diagram below aligns the end-to-end pipeline across six stages, pairing the **original paper / authors' repository** (`PER-Design-Space-Exploration` + `pyJedAI`, audited at commit `eb446095f921af3207bbefd570cc65e818194419`) with **this replication** and highlighting the **module-level differences** on the right.

```mermaid
flowchart TB
    subgraph S1["Stage 1: Data Ingestion & Preprocessing"]
        direction LR
        O1["Original: run_workflow_setup.py + pyJedAI Data\n18 datasets (10 CCER + 8 DER)\nRepo D1/D2 CSVs add redundant 'aggregate value' col\nDefault passes all cols via d1.columns.tolist()"]
        R1["Replication: prepare_benchmarks.py + pem/data.py\n3 real benchmarks (D1, D2, Cora mirror variant)\nPinned pyJedAI commit + SHA-256 / Git blob checks\nExplicitly drops id/label; NFKC + casefold"]
        D1["Diff 1:\n- Scale: 3/18 datasets; Cora is 1,879/62,891 variant\n  (paper Table 2 reports 1,878/62,892)\n- D1/D2 bytes differ: original repo CSVs include\n  extra 'aggregate value' col (~2x file size)"]
        O1 --- R1 -.-> D1
    end

    subgraph S2["Stage 2: Filtering & Candidate Generation"]
        direction LR
        O2["Original: 4 Design-Space Families + 4 SOTA Baselines\n- Families: NN / Join / Blocking / Sorting\n- Baselines: DeepBlocker, Sparkly, PBS, I-PES\nPETopKJoin indexes single chars; ties can exceed k\nPinned PETopKJoin requires two-source linkage"]
        R2["Replication: pem/candidates.py (Join family only)\nStdlib-only sparse char n-gram inverted index\nEmits positive-overlap pairs only; strictly <= k\nDeterministic (-score, target_id) tie-breaking\nSupports linkage (left/right/both) and dedup"]
        D2["Diff 2:\n- Scope: Join family only (no NN embeddings,\n  Blocking/Sorting space, or 4 SOTA baselines)\n- Index granularity: full n-grams vs single chars\n  (no zero-score candidates; strict top-k bound)\n- Native single-source deduplication (Cora)"]
        O2 --- R2 -.-> D2
    end

    subgraph S3["Stage 3: Weighting & Similarity"]
        direction LR
        O3["Original: 270 Join Front-End Configs (Sec. 5.2)\n- Weights: BW / max-norm TF / sklearn TF-IDF\n- Tokenizers: word 1-2 grams, char 3-5 grams\n- Metrics: cosine / Euclidean (top1-2 sqeuclidean)\nEach scheduler tuned with its own best front-end"]
        R3["Replication: pem/candidates.py (vectorize)\n- Weight: joint-corpus smoothed IDF + L2 norm\n  idf(t) = ln((1+N)/(1+df(t))) + 1\n- Tokenizers: char 3-gram / 5-gram\n- Metric: cosine similarity\nAll 4 schedulers share identical candidates/weights"]
        D3["Diff 3:\n- Feature subset: char 3/5-gram + TF-IDF cosine\n  only (no word n-grams, BW/TF, or sqeuclidean)\n- Experimental control: per-scheduler tuning vs\n  controlled ablation on frozen candidate graphs"]
        O3 --- R3 -.-> D3
    end

    subgraph S4["Stage 4: Static Scheduling / Prioritization"]
        direction LR
        O4["Original: pyJedAI DatasetScheduler._emit_pairs\nImplements TOP (EC) / BFS / DFS / HB\n- HB emits best edges in node-mean order\n- Ties use numeric row IDs / insertion order\n- Dedup inserts edge into smaller endpoint only"]
        R4["Replication: pem/scheduling.py (Paper Sec. 6)\nIndependent EC / BFS / DFS / Hybrid\n- Hybrid globally sorts best edges by weight first\n- Ties use deterministic string IDs\n- Dedup inserts both endpoints; dedups on emit"]
        D4["Diff 4 (Core Algorithm Divergence):\n- Hybrid 1st round differs: D1 (B=89) Recall\n  0.0899 vs 0.0112; D2 PR 0.4515 vs 0.4139\n- Dedup neighborhoods: bidirectional vs one-sided\n- Tie keys: string IDs vs numeric row IDs"]
        O4 --- R4 -.-> D4
    end

    subgraph S5["Stage 5: Oracle Matching & Evaluation"]
        direction LR
        O5["Original: pyJedAI Evaluation._generate_auc_data\nPerfect oracle; budgets B = i * |GT| (i = 1..10)\n- AUC divides by L+1 actual emissions; no tail\n- Cross-dataset ranking uses DFT = 1 - PR/PR_max"]
        R5["Replication: pem/evaluation.py (evaluate)\nPerfect oracle; budgets B = i * |GT| (i = 1..10)\n- Primary PR@B: denominator B, constant tail\n- Also reports pyjedai_auc (40 cases, < 1e-12)\n- Explicitly tracks candidate_recall ceiling"]
        D5["Diff 5 (Discrete Metric Conventions):\n- AUC denominator & tail: B + constant tail vs\n  L+1 without tail (e.g., B=4, |GT|=2, L=1 hit\n  gives PR=0.50 vs pyjedai_auc=0.25)\n- Explicitly separates candidate vs ordering error"]
        O5 --- R5 -.-> D5
    end

    subgraph S6["Stage 6: Orchestration, Profiling & Provenance"]
        direction LR
        O6["Original: run_workflow_setup.py + requirements.txt\nSingle-process loop over grid & iterations (10x)\nReports DFT-selected top1-top4 in PER.csv\nUnpinned deps (pyjedai, fasttext, sparkly, etc.)"]
        R6["Replication: run_sweep / benchmark_resources / audit\n- Reports all 42 grid settings without selection\n- 5 randomized blocks in fresh subprocesses (RSS)\n- Zero third-party core deps + SHA-256 provenance\n- 1,888-case component audit (0.0 rerun diff)"]
        D6["Diff 6 (Reproducibility Engineering):\n- Deps: unpinned multi-framework vs stdlib-only\n- Reporting: DFT top-k selection vs full 42-grid\n- Profiling: fresh-process isolation with explicit\n  stage-time vs whole-worker RSS boundaries"]
        O6 --- R6 -.-> D6
    end

    S1 --> S2 --> S3 --> S4 --> S5 --> S6

    classDef orig fill:#EEF2FF,stroke:#4F46E5,stroke-width:1.5px,color:#1E1B4B
    classDef ours fill:#ECFEFF,stroke:#0891B2,stroke-width:1.5px,color:#0F172A
    classDef diff fill:#FFFBEB,stroke:#D97706,stroke-width:1.5px,color:#78350F
    class O1,O2,O3,O4,O5,O6 orig
    class R1,R2,R3,R4,R5,R6 ours
    class D1,D2,D3,D4,D5,D6 diff
```

### Module-by-Module Comparison Summary

| Stage / Module | Original Paper & Authors' Repository (`PER-Design-Space-Exploration` / `pyJedAI`) | This Replication (`progressive_entity_matching`) | Key Differences & Measured Impact |
| :--- | :--- | :--- | :--- |
| **Stage 1**<br>**Data Ingestion & Preprocessing** | Paper §7.1 evaluates **18 datasets**: 10 real linkage (`D1–D10`) + 8 real/synthetic deduplication (`CORA`, `CDDB`, `ABTBUY`, `synthetic10K–300K`, matching `results/PER.csv`); the repo bundles 9 CCER folders (`D1–D8, D10`). Its `D1` and `D2` CSVs contain an extra `aggregate value` column concatenating all attributes, and `run_workflow_setup.py` defaults to passing `d1.columns.tolist()` into `pyjedai.datamodel.Data`. | Focuses on **3 real benchmarks**: D1 Restaurants (`339 / 2,256`, `89` true pairs), D2 Abt-Buy (`1,076 / 1,076`, `1,076` true pairs), and a Cora mirror variant (`1,879` records, `62,891` true pairs). [`scripts/prepare_benchmarks.py`](scripts/prepare_benchmarks.py) pins `pyJedAI` commit `eb446095...` and verifies byte length, Git blob SHA, and SHA-256. [`src/pem/data.py`](src/pem/data.py) explicitly drops `id` (and Cora's `label`) and applies NFKC, `casefold()`, and whitespace folding. | **Scope & input bytes:** 3 vs. 18 datasets; Cora is explicitly labeled a mirror variant (`1,879 / 62,891` vs. paper Table 2's `1,878 / 62,892`). Original repo CSVs for `D1/rest1.csv` (`15,649 B`) and `D2/abt.csv` (`668,161 B`) are nearly 2x larger than the pinned `pyJedAI` mirror (`8,976 B` / `335,959 B`) due to the redundant `aggregate value` column. |
| **Stage 2**<br>**Filtering & Candidate Generation** | Paper §5 defines **4 workflow families**—NN (`EmbeddingsNNBPM` + FAISS), Join (`TopKJoinPM`), Blocking (`PESM` with Token Blocking, Block Purging, 80% Block Filtering), and Sorting (`GlobalPSNM` / `LocalPSNM`)—and §7.7 compares against **4 SOTA baselines** (DeepBlocker, Sparkly, Progressive Block Scheduling, I-PES). In pinned `pyJedAI`, `PETopKJoin` indexes single characters (allowing zero-score pairs without shared q-grams), can keep > `k` tied candidates when `store_neighborhoods=False`, and requires two sources. | Focuses on the **Join family** via [`src/pem/candidates.py`](src/pem/candidates.py) using a pure-stdlib sparse dictionary inverted index over full character n-grams. Emits strictly positive-overlap pairs (`score > 0`) and at most `k` neighbors per query (`heapq.nsmallest` keyed by `(-score, target_id)`). Natively supports both linkage (`left`, `right`, `both`) and single-source deduplication (removing self-pairs and canonicalizing `(min, max)`). | **Narrower scope & cleaner join semantics:** Excludes neural embeddings, Blocking/Sorting space, and SOTA baselines. On an `abc`/`abd` 3-gram fixture, pinned `PETopKJoin` emits a zero-score pair while ours emits none; boundary ties never exceed `k`; deduplication join is independently supported rather than copied from `PETopKJoin`. |
| **Stage 3**<br>**Weighting & Similarity** | Paper §5.2 / Table 3 explores **270 Join configurations**: `indexing` in `{smallest, largest, both}`, `similarity` in `{cosine, Euclidean}`, `k` in `{1, 5, 10}`, `weighting` in `{BW, max-normalized TF, TF-IDF}` (via `scikit-learn` `FrequencyEvaluator`), and `tokenizer` in `{word 1/2-grams, char 3/4/5-grams}`. Authors' `join_experiments_top_1..4.json` pair each scheduler with its own best front-end (`BFS`/`HB`: `char 5-gram + sqeuclidean + k=5 + bilateral`; `TOP`/EC: `word 1-gram + cosine + k=10 + reverse`; `DFS`: `word 1-gram + cosine + k=1 + bilateral`). | [`src/pem/candidates.py`](src/pem/candidates.py) fixes character n-grams (`ngram in {3, 5}`), joint-corpus smoothed IDF `idf(t) = ln((1 + N) / (1 + df(t))) + 1`, and L2-normalized cosine similarity across a **42-setting grid** (18 linkage settings each for D1/D2 + 6 dedup settings for Cora). Within every setting, **all four schedulers receive identical candidates and weights**. | **Controlled ablation vs. joint tuning:** Omits word n-grams, BW/TF, and Euclidean/`sqeuclidean`. Holding the candidate graph constant isolates scheduling quality from upstream front-end differences. |
| **Stage 4**<br>**Static Scheduling** | Paper §6 defines static EC, BFS, DFS, and Hybrid (specifying that Hybrid globally sorts each node's best edge by weight before continuing in node-mean DFS order). Executable audit of pinned `pyJedAI` `DatasetScheduler._emit_pairs` ([`docs/replication_audit.md`](docs/replication_audit.md)) shows: (1) `HB` emits first-round best edges in **node-mean order** without the global sort; (2) ties follow numeric row IDs or insertion order; (3) deduplication inserts each edge only into the smaller endpoint's neighborhood. | [`src/pem/scheduling.py`](src/pem/scheduling.py) implements `EC`, `BFS`, `DFS`, and `Hybrid` directly from paper §6: (1) `Hybrid` **globally sorts all nodes' best edges** by descending weight first; (2) deterministic string-ID tie-breaking everywhere; (3) deduplication inserts undirected edges into **both** endpoints' neighborhoods and deduplicates emissions without consuming budget slots. | **Substantive algorithmic divergence:** Across 100 random bipartite graphs (1,888 cases), EC/BFS/DFS match 100% while Hybrid differs in 174 cases. With aligned IDs, D1 (`B = 89`) gives Recall **`0.0899`** vs. upstream `HB` **`0.0112`**; D2 (`B = 1,076`) matches at Recall `0.8476` but differs in PR (**`0.4515`** vs. **`0.4139`**). Cora also diverges on BFS/DFS/Hybrid due to one-sided vs. bidirectional neighborhoods. |
| **Stage 5**<br>**Oracle Matching & Evaluation** | Uses ground truth as a perfect oracle with budgets `B = i * |GT|` (`i = 1..10`). Pinned `pyJedAI` `Evaluation._generate_auc_data` computes `AUC = sum(R(b), b=1..L) / (L + 1)` over actual emissions `L`, with **no tail padding** after candidate exhaustion. Paper §7.1 ranks configurations by average distance from the top: `DFT = 1 - PR(s) / PR_max`. | Uses the same perfect oracle and 10 budgets `B = i * |GT|`. [`src/pem/evaluation.py`](src/pem/evaluation.py) reports both **`progressive_recall`** (`sum(R(b), b=1..B) / B`, holding recall constant after exhaustion) and **`pyjedai_auc`** (verified within `1e-12` against the pinned method across 40 cases), plus **`candidate_recall`** separately. | **Metric convention clarity:** Avoids silent AUC mismatch when `L < B` (e.g., `B = 4`, `|GT| = 2`, 1 emitted hit gives `PR = 0.50` vs. `pyjedai_auc = 0.25`). Separating `candidate_recall` directly distinguishes D1's ordering failure (`100%` candidate recall) from Cora's candidate ceiling (`16.09%`). |
| **Stage 6**<br>**Orchestration, Profiling & Provenance** | `requirements.txt` lists unpinned `pyjedai`, `datasets`, `optuna`, `fasttext`, `torchtext`, and `sparkly` (evaluated on Ubuntu 22.04 / Python 3.8 / 64 GB RAM / RTX 2080). `run_workflow_setup.py` runs grid combinations and `iterations` (default 10) in a single process and reports DFT-selected `top1–top4` in `results/PER.csv`, without input checksums or process-isolated RSS. | Core code uses **Python stdlib only** (clean-env rerun reproduces 120 baseline rows, 1,680 grid rows, and 75 resource jobs with **`0.0` max error**). [`scripts/run_sweep.py`](scripts/run_sweep.py) reports all 42 settings without label-based selection; [`scripts/benchmark_resources.py`](scripts/benchmark_resources.py) runs 1 warm-up + 5 randomized blocks in **fresh subprocesses** separating stage wall time from whole-worker peak RSS; [`src/pem/provenance.py`](src/pem/provenance.py) and [`scripts/audit_reference.py`](scripts/audit_reference.py) record SHA-256 hashes, sanitized paths, and 1,888 audit checks. | **Reproducibility & measurement boundaries:** Zero third-party core dependencies, full checksum provenance, and process-isolated resource profiling showing candidate generation dominates runtime (D1 `65.9 ms`, D2 `983.2 ms`, Cora `8.31 s`) while schedulers take `1.53–23.52 ms`. |

## Evaluation Plan

| Measure | Purpose |
| --- | --- |
| Candidate recall | Check how many ground-truth matches survive candidate generation |
| Recall at budget B | Measure the fraction of all ground-truth matches found after at most B comparisons |
| Progressive recall | Evaluate how early matches are found, following the paper's definition |
| Preprocessing and scheduling time | Account for the work needed before and during candidate ordering |
| Whole-worker peak process RSS | Five fresh-process trials per stage; includes interpreter and input loading |

Ground-truth labels may be used to simulate a perfect verifier when evaluating scheduling, consistent with the paper's evaluation setting. This isolates ordering quality from errors made by a learned matcher. It does not demonstrate the accuracy of a deployed matching model.

Correctness checks cover duplicate candidate removal, budget limits, tie handling, recall calculations, benchmark preparation, and budget multipliers. Experiments record dataset versions, preprocessing, parameters, seeds where applicable, hardware, software versions, and timing boundaries. Ground-truth labels used for evaluation must not leak into candidate scores or scheduling decisions.

## Repository Structure

| Path | Contents |
| --- | --- |
| `src/pem/` | CSV loading, candidate generation, weighting, scheduling, and evaluation |
| `tests/` | Correctness tests and small test fixtures |
| `configs/` | Dataset and experiment configurations |
| `scripts/` | Benchmark preparation, experiment runner, reference checks, and result summary |
| `data/` | Dataset acquisition instructions and local data |
| `data/fixtures/` | Original synthetic linkage and deduplication examples |
| `docs/` | Imported discussion notes and implementation plan |
| `references/` | Reference inventory; local paper PDFs and authors' archive are Git ignored |
| `results/` | First curated benchmark results, provenance, and reference verification |
| `report/` | Technical report PDF, Markdown/HTML, portrait figures, evidence registry, and completion checks |
| `presentation/` | 15-slide deck with speaker notes, its build script, and the per-member presentation script |
| `outputs/` | Generated runs, Git ignored |

## Setup and Reproduction

Requires **Python 3.9+**. The baseline uses only the standard library; no model downloads, Docker, or third-party packages are required. Run from the repository root:

```bash
# Correctness tests
PYTHONPATH=src python3 -m unittest discover -s tests -v

# Cross-table linkage demo
python3 scripts/run_experiment.py --config configs/demo_linkage.json --output outputs/demo_linkage

# Single-table deduplication demo
python3 scripts/run_experiment.py --config configs/demo_deduplication.json --output outputs/demo_deduplication
```

On Windows, set `$env:PYTHONPATH = "src"` and run the same commands with `python`.
`scripts/benchmark_resources.py` then reads peak memory through
`GetProcessMemoryInfo` instead of the POSIX-only `resource` module and records the
method in `results/resource_manifest.json`. Timing and RSS values are host-specific
and are not pooled across machines. Text files are stored with LF endings
(`.gitattributes`) because the evidence registry hashes file bytes.

For the first real-data baseline:

```bash
# Sources are checksum-verified and pinned to a specific public repository commit.
python3 scripts/prepare_benchmarks.py --download
python3 scripts/verify_reference.py
for dataset in d1_restaurants d2_abt_buy cora_large_variant; do
    python3 scripts/run_experiment.py --config "configs/benchmarks/${dataset}.json" --output "outputs/benchmarks/${dataset}"
done
python3 scripts/summarize_benchmarks.py
```

Without `--download`, preparation validates and reuses cached sources offline.
Real configurations derive ten budgets using `budget_multipliers = [1, ..., 10]`
times the number of unique true pairs. Cora is explicitly labeled a mirror variant
because its counts differ from the paper.

The experiment runner finds `src/` automatically. Configuration input paths are relative to the configuration file. See [data format and acquisition](data/README.md).

Each run writes:

- `metrics.csv`: candidate recall, Recall@B, fixed-budget progressive recall, pinned pyJedAI-compatible AUC, and timing across strategies and budgets.
- `curves.csv`: recall at each actual verification position, including position zero.
- `orders.csv`: pair ranking, similarity, and oracle outcome for inspection.
- `config.json`: configuration snapshot.
- `metadata.json`: input/source hashes, environment, timing boundaries, and whole-run traced Python allocation peak. Exported absolute project paths become repository-relative paths; external paths use anonymous aliases. Original config-relative paths retain their config-file base.

All strategies share the same candidates and scores. Node-centric linkage scheduling uses the configured partition (`left` by default). Ties use string IDs. `progressive_recall` is `sum(R(b), b=1..B)/B`, with a constant tail after exhaustion. The separate `pyjedai_auc` uses actual emissions L and denominator L+1, without padding. It agrees with the actual pinned upstream method in 40 reference cases; the original experimental dependency version is unknown. See the [audit](docs/replication_audit.md) for metric and Hybrid scheduling differences.

Scheduling time is measured once at the largest configured budget, not independently for each budget. Timings are single-run diagnostics. Synthetic demos enable `tracemalloc`; real baseline configurations disable it. When enabled, the peak includes evaluation and output rows and is not a per-strategy RSS measurement. These diagnostics are not yet publication-quality resource benchmarks.

For parameter sensitivity and resource benchmarks:

```bash
python3 scripts/run_sweep.py
python3 scripts/benchmark_resources.py
```

The predeclared [protocol](configs/experiment_protocol.json) fixes the full grid,
selection policy, repetition count, and randomized sequential job order. All
settings are retained. Resource trials use separate processes and verify their
output signatures; stage timers exclude loading and process startup, whereas RSS
includes the worker's full lifetime through the stage. Intervals are observed
min–max ranges, not confidence intervals.

Plotting is optional and uses a separate **Python 3.12** environment:

```bash
uv venv .venv_plot --python 3.12
uv pip install --python .venv_plot/bin/python -r requirements_plotting.txt
.venv_plot/bin/python scripts/plot_results.py
python3 scripts/summarize_stage2.py
```

Four figures are saved in PNG, SVG, and PDF. The plotted results are measured
data, not generated illustrations. The current plotting run used the pinned
packages already cached on this machine; cold package installation remains
unverified. Core experiment commands still need only Python's standard library.

```bash
# Fresh source tree and empty venv; re-prepare pinned cached inputs and compare baseline quality.
python3 scripts/verify_reproduction.py

# Also repeat all 42 settings and 75 isolated resource jobs.
python3 scripts/verify_reproduction.py --full
```

The default check covers core tests, reference verification, and 120 fixed-baseline
rows. The completed `--full` run additionally reproduced all 1,680 grid rows and
completed 75 resource jobs with matching output signatures. A separate fresh
environment successfully installed plotting/PDF-check packages from cached wheels
and generated report figures. Cold network access/online dependency resolution
remain unverified because this host failed DNS resolution.

Do not use the upstream repository's installation instructions as if they were setup instructions for this repository; the dependency requirements may differ.

## Data and Results

Fixtures are synthetic pipeline checks. The real-data baseline uses D1 Restaurants, D2 Abt–Buy, and a Cora mirror variant. See [data acquisition and terms](data/README.md), [first measured results](results/first_real_data_baseline.md), and [replication audit](docs/replication_audit.md). Dataset-specific usage terms remain unresolved; raw data and reference code stay outside version control.

Only results generated by this implementation will be presented as our replication results. Comparisons with published results will identify differences in datasets, parameters, hardware, and measurement methods.

| Output | Contents |
| --- | --- |
| [Stage-two analysis](results/stage2_analysis.md) | Sensitivity, diagnostics, resource tables, four figures, and comparison limits |
| [Ranking diagnostics](results/ranking_diagnostics.md) | Score separation, per-query rank of true matches, and recall at candidate-scaled budgets |
| [Three-dataset Table 5 replay](results/table5_comparison/README.md) | Published Join settings replayed on D1, D2, and DBLP–ACM, with shared-candidate alignment |
| [Sweep metrics](results/sweep_metrics.csv) | All 42 configurations × four strategies × ten budgets |
| [Resource summary](results/resource_summary.csv) | Medians and observed ranges across five isolated trials per stage |
| [Figures](results/figures/) | Baseline progression, candidate sensitivity, scheduling sensitivity, and resources |
| [Reproduction verification](results/reproduction_verification.json) | Fresh-environment baseline quality check and recorded scope |
| [Full reproduction verification](results/full_reproduction_verification.json) | Complete grid/resource rerun in a fresh stdlib-only environment |
| [English technical report](report/DSC5003-report.pdf) | Includes the Table 5 replay; team review pending |
| [Report rebuild and checklist](report/README.md) | Source, evidence, PDF validation, metadata, and explicit scope exclusions |

## TODO and Research Workflow

This is a research paper replication project. Use research skills for paper-related
work: `research-lookup` for literature discovery and source retrieval, and
`scientific-critical-thinking` for experimental design and evidence appraisal.
Ground algorithm definitions in the original paper and identify source locations.
Keep published results, our measured results, and proposed extensions distinct.
Routine edits to existing project notes do not require a new literature search.

### Completed Baseline

- [x] Organize the paper, discussion notes, and authors' reference archive.
- [x] Implement CSV loading and sparse character n-gram TF-IDF candidate generation.
- [x] Independently implement EC, BFS, DFS, and Hybrid scheduling.
- [x] Implement oracle evaluation, multi-budget metrics, and experiment metadata.
- [x] Add correctness tests and runnable synthetic linkage/deduplication demos.

### P0 — Real Data and Evaluation Alignment

- [x] Acquire three labeled real datasets covering linkage and deduplication; identify Cora as a mirror variant rather than an exact paper dataset.
- [x] Pin source versions and hashes, record preprocessing, and add repeatable conversion scripts with input validation.
- [x] Check the pinned reference's AUC method; document differences and verify 40 cases against the actual method.
- [x] Audit paper-versus-code scheduling and record candidate-generation conventions, with section/code references and a fixture demonstrating the Hybrid discrepancy.
- [x] Expand executable source checks to 100 random graphs (1,888 strategy/budget cases), three real shared candidate graphs, 480 AUC checks, and nine Join fixtures; document Hybrid, deduplication, tie-order, zero-score, and top-k differences in [the source audit](docs/replication_audit.md#expanded-executable-component-audit-23-november-2026). Run `python3 scripts/audit_reference.py` after benchmark preparation.
- [ ] Run the complete original dependency environment with matched preprocessing and candidate generation; current component checks do not establish end-to-end equivalence.
- [x] Add real-data configurations and the paper's budgets `B = i * |ground_truth|` for `i = 1, ..., 10`.
- [x] Run the first four-strategy comparisons on identical candidates and weights, recording candidate recall; save 120 metric rows.
- [ ] Resolve dataset-specific usage terms; the mirror's software license is not assumed to cover benchmark data.
- [ ] Identify the original experimental dependency revision and exact original Cora data, if obtainable; otherwise retain these limitations in the final comparison.

### P1 — Experiments and Analysis

- [x] Run the 42-setting character 3/5-gram, `k = 1/5/10`, and indexing-direction grid; save all 1,680 metric rows and configuration/input/source provenance.
- [x] Keep the fixed baseline separate from the grid; report descriptive sensitivity without selecting a label-tuned setting as independently validated.
- [x] Measure candidate generation and scheduling in randomized sequential blocks: one discarded warm-up block and five measured blocks, using fresh workers.
- [x] Measure full-worker peak process RSS per strategy, including its input-loading baseline; keep it distinct from incremental algorithm memory and Python allocation tracing.
- [x] Export Recall@B/PR curves, sensitivity figures, and timing/memory tables from saved outputs; inspect all four figures.
- [x] Compare bounded findings with paper §7.3 and explain settings that prevent a direct numerical comparison; exact published-number reproduction remains outside this completed comparison.
- [x] Analyze D1's ambiguous high scores, D2's candidate-set trade-off, and Cora's candidate-recall ceiling; keep observations separate from causal explanations.
- [x] Save complete grid/resource results, figures, provenance, and the remaining limitations of the focused replication.

Repeated timing runs measure execution variability; they do not constitute additional
independent datasets or new evidence of matching effectiveness.

### P2 — Reproduction and Course Submission

- [x] Verify 29 tests, all 120 baseline quality rows, all 1,680 grid rows, and 75 resource jobs in a fresh source tree and empty venv using checksum-verified cached inputs.
- [x] Verify fresh offline wheel installation of the pinned plotting/PDF-check dependencies and generate report figures.
- [ ] Cold external dataset acquisition and online dependency resolution: attempted, but blocked by execution-host DNS resolution failure; no success is claimed.
- [x] Generate `report/DSC5003-report.pdf`, Markdown, standalone HTML, and reproducible source, covering all technical report sections, measured results, limitations, references, and explicit administrative fields.
- [x] Validate PDF text/tables, layout, figures, evidence hashes, reproduction artifacts, and local links; verify the repository URL through authenticated GitHub API read access.
- [x] Supply group member names, undergraduate majors, and a drafted contribution statement in `report/team_metadata.json`.
- [ ] Confirm the drafted contribution wording matches each member's actual work.
- [ ] Video: the [9-minute presentation script](presentation/script.md) and [recording guide](docs/video_script.md) are ready. Record, upload to a file-sharing service, put the public link into `report/team_metadata.json` under `video_url`, then rebuild the report.
- [ ] Finish human scientific review and confirm the submission deadline / later course instructions. No commit, push, upload, or course submission is performed without the team's confirmation.

### Optional Extension — After the Baseline Experiments

- [ ] Investigate budget-aware scheduling or graph-based strategy selection with a prespecified evaluation protocol and fair fixed-strategy baselines; label this as our extension rather than an original paper contribution.

Current handoff: [technical report](report/DSC5003-report.pdf) and [P2 completion checklist](report/completion_checklist.md). Remaining human review items and the video link are listed separately.
See [implementation decisions](docs/implementation_plan.md) for current conventions.

## Team Workflow

- Work on feature branches and submit pull requests for review.
- Keep changes focused and document meaningful implementation decisions.
- Add correctness checks alongside algorithm implementations.
- Record each member's actual contributions for the final report.

Team members (all Data Science): Pan Haonian, WANG Yashi, LIN Zhijian, Tao Shen, and Yihui Li.
Individual contribution wording is drafted in `report/team_metadata.json`; confirm it before submission.

## Course Deliverables

- **Source code (30%):** Original core implementation, tests, evaluation code, data access instructions, and reproducible documentation.
- **Video demonstration (20%):** An 8–10 minute explanation of the paper, implementation, and experimental results. The [recording guide](docs/video_script.md) follows the [9-minute presentation script](presentation/script.md), and the accessible video link will be included in the final report.
- **Written report (50%):** Paper overview, implementation strategy, correctness validation, experimental setup and results, deviations, limitations, contribution statement, references, and deliverable links.

The [technical report PDF](report/DSC5003-report.pdf) is available with
[Markdown](report/DSC5003-report.md), [HTML](report/DSC5003-report.html), and
[rebuild instructions](report/README.md). Its technical content is complete for
this focused replication. Team information is filled in; the contribution
wording, the video link, and human review remain pending. Group member names
and student numbers appear on the report's first page.

A [15-slide presentation deck](presentation/DSC5003-presentation.pptx) with
speaker notes, its [build script](presentation/build_ppt.py), and the
[per-member script](presentation/script.md) are in `presentation/`.

## Attribution

The original paper and authors' repository are the main references. Any reused or adapted code must be explicitly attributed and comply with its applicable license. Our implementation, adapted components, and upstream baselines will be clearly distinguished.

```bibtex
@article{maciejewski2025progressive,
  author = {Maciejewski, Jakub and Nikoletos, Konstantinos and
            Papadakis, George and Velegrakis, Yannis},
  title = {Progressive Entity Matching: A Design Space Exploration},
  journal = {Proceedings of the ACM on Management of Data},
  volume = {3},
  number = {1},
  articleno = {65},
  year = {2025},
  doi = {10.1145/3709715}
}
```
