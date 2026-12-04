# Progressive Entity Matching: A Focused Replication

DSC-5003 · Technical report

PAN Haonian (60029039) · WANG Yashi (60926887) · LIN Zhijian (60506371) · LI Yihui (60451042) · SHEN Tao (60797526)

## Abstract

We independently implement a subset of “Progressive Entity Matching: A Design Space Exploration” (Maciejewski et al., 2025) to study how candidate-pair ordering affects early match discovery under a comparison budget. A sparse character n-gram TF-IDF cosine join supplies candidates to four schedulers: EC, BFS, DFS, and Hybrid. All schedulers receive identical candidates and weights within each configuration. Ground-truth labels simulate a perfect verifier and are excluded from candidate scoring and scheduling.

The controlled evaluation uses two linkage benchmarks and a Cora deduplication mirror. It includes a fixed baseline, a sensitivity analysis over 42 configurations, and 75 fresh-process resource trials. On Abt–Buy at 1,076 comparisons, EC recalls 63.85% of true pairs while BFS and Hybrid recall 84.76%. Cora’s top-10 candidate recall is 16.09%, which limits every scheduler. A separate replay of the four published Join configurations closely matches the Abt–Buy and DBLP–ACM results and shows larger deviations on Restaurants.

| Evaluation component | Coverage |
| --- | --- |
| Fixed baseline | 3 datasets × 4 schedulers × 10 budgets = 120 rows |
| Sensitivity grid | 42 settings × 4 schedulers × 10 budgets = 1,680 rows |
| Resource trials | 15 dataset/stage groups × 5 measured trials = 75 jobs |
| Correctness and reproduction | 29 tests; 40 upstream AUC checks; complete grid reproduced |

<!-- pagebreak -->

## 1. Introduction

Progressive entity matching aims to identify matching record pairs early when only a limited number of pairs can be verified. Maciejewski et al. (2025) organize this problem into filtering, weighting, scheduling, and matching in “Progressive Entity Matching: A Design Space Exploration,” published in Proceedings of the ACM on Management of Data (SIGMOD 2025). They evaluate workflow configurations across 10 record-linkage and 8 deduplication datasets.

We study how scheduling affects early recall when candidate pairs and similarity weights are held fixed. The scheduling layer offers a controlled comparison because each strategy orders the same weighted candidate graph. We also evaluate the published Join configurations separately to compare with the original numerical results.

The independent implementation combines a sparse Join-family candidate generator with four static schedulers. Its output is a ranked list of candidate pairs. The scope excludes neural embeddings, learned verification, the full Blocking and Sorting design space, streaming ingestion, and entity clustering.

## 2. Methods

| Stage | Representation | Implementation |
| --- | --- | --- |
| Filtering | Sparse per-query overlap scores | Character n-gram inverted index; retain positive-score top-k neighbors |
| Weighting | L2-normalized sparse vectors | Joint-corpus smoothed TF-IDF and cosine similarity |
| Scheduling | Weighted candidate edges / neighborhoods | EC, BFS, DFS, or Hybrid, truncated by a verification budget |
| Matching / evaluation | Positive-pair set | Oracle membership lookup; labels read only after candidates are generated |

The code separates CSV validation, candidate generation, scheduling, and evaluation under src/pem/. Experiment scripts save configurations, source/input hashes, ranked pairs, and curves. Raw datasets and reference-library sources remain outside version control. No upstream scheduling or candidate-generation source is copied into the core implementation; reference methods are used only in checksum-verified comparison scripts.

### 2.1 Candidate generation and weighting

Record attributes are concatenated without using column names. IDs are excluded, as is Cora's identifier-like label field. Unicode NFKC normalization, case folding, and whitespace compression are applied consistently. Character n-grams are counted; empty or short texts may yield no candidates rather than fabricated zero-score neighbors.

```text
idf(t) = ln((1 + N) / (1 + df(t))) + 1
w(t,d) = count(t,d) * idf(t)
v(d) = w(d) / ||w(d)||_2
sim(a,b) = dot(v(a), v(b))
```

For linkage, IDF is fitted on the union of both record sources. An inverted index accumulates dot-product scores only for overlapping terms. The top k positive-overlap targets are retained for each query; bilateral indexing unions two directed joins and keeps the maximum score for repeated pairs. For deduplication, each record queries the shared index, self-pairs are excluded, and the undirected top-k lists are canonicalized and unioned. Consequently, final undirected degree can exceed k.

Candidate construction uses sparse dictionaries rather than a dense Cartesian-product matrix. Its work depends on term postings visited by each query and can still approach quadratic behavior on common n-grams. Selecting k targets per query uses a heap-based top-k operation. Vector and graph storage depend on represented terms and retained edges; the implementation does not claim a new asymptotic improvement over the original approach.

### 2.2 Scheduling algorithms and data structures

| Method | Ordering rule |
| --- | --- |
| EC | Globally sort edges by decreasing weight, then retain the budget prefix. |
| DFS | Rank nodes by mean incident-edge weight; exhaust each sorted neighborhood before moving to the next node. |
| BFS | Use the same node ranking, then emit one neighborhood position per node per round. |
| Hybrid | Globally sort each neighborhood's best edge; afterward visit remaining edges in node-mean order. |

EC uses a full sort, costing O(E log E); it does not implement the paper's bounded-heap optimization. Node-centric methods sort nodes and neighborhoods, with O(E + V log V + sum_v degree(v) log degree(v)) work. Lists hold sorted neighborhoods and a set prevents duplicate emissions. Linkage schedules one declared partition (left by default). Deduplication represents both endpoints; duplicate adjacency entries consume their local round position but not a verification-budget slot. Ties use string IDs deterministically.

These BFS and DFS names describe scheduling of candidate neighborhoods, not ordinary traversal of connected components. The ranking is static: verification outcomes do not update it. The implemented Hybrid follows the global first-edge sort (Maciejewski et al., 2025, Section 6). The pinned pyJedAI HB routine emits first edges in node-mean order (AI Team – University of Athens, 2026). Our audit records this implementation difference.

## 3. Validation and metrics

The local suite has 29 passing tests. It checks hand-computed strategy orders, input-order invariance under ties, budget prefixes, undirected duplicate removal, sparse joins against exhaustive cosine calculation, empty/invalid inputs, ID and label isolation, dataset preparation, grid coverage, resource signatures, and end-to-end demos. These checks support implementation correctness on the covered cases; they are not a proof of equivalence to every upstream workflow.

Let T be the set of all unique true pairs, C the generated candidates, and R(b) the fraction of T found after the first b comparisons. Candidate recall is |C ∩ T| / |T|. Recall@B uses the actually available prefix, so missing candidates remain false negatives. The perfect oracle is an evaluation device; it does not measure the accuracy of a real verification model.

```text
Fixed-budget PR@B = (R(1) + ... + R(B)) / B
Pinned pyJedAI AUC = (R(1) + ... + R(L)) / (L + 1)
L = min(B, number of available candidates)
```

For fixed-budget PR, recall stays constant after candidates are exhausted; at B=0 the value is zero. The compatible pyJedAI column has no padded tail and uses actual emissions plus one in the denominator. For example, one true emission out of two total matches with B=4 gives fixed-budget PR=0.5 and compatible AUC=0.25. These are separately named columns and are never interchanged.

The compatible metric was checked on 40 cases against the actual checksum-verified _generate_auc_data method extracted through Python AST, with tolerance 1e-12. A tie-free bipartite fixture also confirms EC/TOP, BFS, and DFS agreement while exposing the expected Hybrid/HB difference. Compatibility is bounded to batch size one and no label-based early-stop mode; the library revision used for the original paper is unknown.

An expanded source audit checks 1,888 strategy/budget cases on 100 random bipartite graphs, three real shared candidate graphs, 480 real-data AUC values, and nine Join fixtures. With aligned ID ordering, EC/BFS/DFS match the full D1 and D2 sequences. Cora's node-centric sequences differ because our deduplication neighborhoods include both endpoints while the upstream driver inserts only the smaller endpoint. Numeric versus string-ID ties also change some sequences. These are component checks with shared locally generated scores, not a run of the complete original pipeline.

Candidate construction also differs: upstream's vectorizer path indexes individual characters, permitting zero-score pairs without shared q-grams. Its no-neighborhood-cache selection path can retain more than k tied neighbors, whereas our join always keeps at most k positive-overlap neighbors per query. Upstream selection favors numeric target IDs; ours uses string IDs. Exact upstream vectorization and full end-to-end equivalence remain unverified. Existing experiments evaluate the declared independent variant.

## 4. Experimental setup

| Dataset | Records | Unique true pairs | Relation to paper |
| --- | --- | --- | --- |
| Restaurants (D1) | 339 / 2,256 | 89 | Same counts as Table 1 |
| Abt–Buy (D2) | 1,076 / 1,076 | 1,076 | Same counts as Table 1 |
| Cora mirror variant | 1,879 | 62,891 | Different version from Table 2 |

Inputs are pinned to pyJedAI commit eb446095f921af3207bbefd570cc65e818194419 (AI Team – University of Athens, 2026). File length, Git blob SHA, and SHA-256 are checked before conversion. Cora has 1,879 records and 62,891 distinct positive pairs, versus 1,878 and 62,892 in the paper. Its 73,147 raw label rows contain 10,256 redundant entries after orientation canonicalization. We preserve all records and do not manufacture a match or remove a record to force the published counts.

The fixed baseline uses 3-grams, k=10, cosine, right-side indexing, and left-partition scheduling for linkage. The complete grid tests 3/5-grams, k=1/5/10, and left/right/both indexing: 18 linkage settings per dataset and six deduplication settings. Every setting is reported; labels are used for evaluation, not to claim independently validated tuning. The ten budgets are B=i×|T| for i=1,...,10, following the paper's experimental budget scale.

Resource trials use the fixed baseline. One warm-up block is discarded, followed by five measured blocks; each block shuffles all 15 dataset-stage jobs with seed 5003 and runs them sequentially. Every job starts a new Python process with fixed PYTHONHASHSEED. Candidate workers load source records; scheduler workers load the same candidate snapshot. Output hashes must match the reference ordering before a trial is accepted.

Timing excludes process startup, imports, input loading, hashing, and output serialization. RSS is the full worker lifetime peak through the measured stage, including interpreter and loaded inputs, converted from the platform's getrusage units. The two measures have different boundaries. Min–max ranges summarize five observations; they are not confidence intervals or evidence of five independent datasets.

| Item | Recorded environment |
| --- | --- |
| Experiment Python | 3.9.6 (default, May 22 2026, 11:13:45)  |
| Operating system | macOS-26.7.3-arm64-arm-64bit |
| Architecture | arm64; resource manifest CPU string: arm |
| Core dependencies | Python standard library only |
| Plotting environment | Python 3.12; Matplotlib 3.11.2; NumPy 2.5.5 |
| Resource stage budget | Largest configured budget, measured separately from input loading |

## 5. Results

### 5.1 Fixed baseline and early effectiveness

| Dataset / budget | EC | BFS | DFS | Hybrid |
| --- | --- | --- | --- | --- |
| Restaurants (D1) / B=89 | 0.0112 | 0.0112 | 0.0000 | 0.0899 |
| Abt–Buy (D2) / B=1,076 | 0.6385 | 0.8476 | 0.0994 | 0.8476 |
| Cora mirror variant / B=62,891 | 0.1609 | 0.1609 | 0.1609 | 0.1609 |

Table 1. Fixed-baseline Recall@B at a budget equal to the number of unique true pairs. All schedulers use identical candidates and weights within each dataset.

Abt–Buy shows a clear ordering effect in this fixed configuration: BFS and Hybrid find 84.76% of the 1,076 matches by budget 1,076, compared with EC's 63.85% and DFS's 9.94%. Hybrid has higher fixed-budget PR than BFS at this first budget (0.4515 versus 0.4139). This does not establish a universal ranking or statistical significance.

Restaurants retains all true pairs in the baseline candidate set, yet its early ordering is poor: EC finds one true pair in its first 89 comparisons, and 78 of those 89 pairs have cosine above 0.999999 while none of them is a match. Ranking diagnostics separate the mechanisms. Every true pair is the best-scored candidate inside its own query, but the best true pair reaches only 0.9367, below the saturated near-duplicate block, and queries that contain a match have a lower median neighbourhood score (0.2552) than queries that do not (0.3284). Global score ordering is therefore dominated by near-identical non-matches, while node-mean ordering spends budget on queries that cannot pay off. The same dataset and budget reach 0.7416 recall under the authors' published Join configuration in §7.1, so the fixed front-end accounts for most of the gap. These measurements describe the fixed configuration and do not establish a causal effect of preprocessing or tie-breaking.

Cora's candidate recall is 0.1609 with 13,079 retained pairs. Even the smallest configured budget, 62,891, exceeds that candidate count, so final recall is identical for every scheduler across the ten budgets; the fixed-budget table therefore ranks candidate generation rather than ordering. Re-scoring the same four schedules at budgets scaled to the candidate graph exposes the differences the paper budget hides: at 50% of the candidates EC reaches 0.0989 and BFS 0.0894, and every scheduler saturates at 0.1609 only at full coverage. This remains principally a candidate-generation limitation, not evidence that ordering can recover discarded pairs.

Both diagnostics come from the ranking-diagnostics script in scripts/ and are reported under results/. They reuse the frozen candidate graphs and the committed budgets, reproduce the fixed baseline at every shared budget, and add descriptive statistics only; no configuration is selected from them.

<!-- pagebreak -->

![Figure 1. Fixed-baseline progression. Rows correspond to D1, D2, and the Cora mirror variant; columns show Recall@B and fixed-budget PR@B. Dashed gray lines in the recall panels mark the candidate-recall ceilings. Recall is held constant after candidates are exhausted. The budget axis is normalized by the number of all unique true pairs.](figures/baseline.png)

Figure 1. Fixed-baseline progression. Rows correspond to D1, D2, and the Cora mirror variant; columns show Recall@B and fixed-budget PR@B. Dashed gray lines in the recall panels mark the candidate-recall ceilings. Recall is held constant after candidates are exhausted. The budget axis is normalized by the number of all unique true pairs.

<!-- pagebreak -->

### 5.2 Complete-grid sensitivity

| Dataset | Strategy | Settings | Median mean PR | Range |
| --- | --- | --- | --- | --- |
| Restaurants (D1) | EC | 18 | 0.4954 | 0.4014–0.5903 |
| Restaurants (D1) | BFS | 18 | 0.4524 | 0.3670–0.5903 |
| Restaurants (D1) | DFS | 18 | 0.0010 | 0.0000–0.5903 |
| Restaurants (D1) | Hybrid | 18 | 0.5903 | 0.5711–0.6037 |
| Abt–Buy (D2) | EC | 18 | 0.7303 | 0.6590–0.7838 |
| Abt–Buy (D2) | BFS | 18 | 0.7555 | 0.6590–0.7905 |
| Abt–Buy (D2) | DFS | 18 | 0.4708 | 0.1865–0.7818 |
| Abt–Buy (D2) | Hybrid | 18 | 0.7402 | 0.6590–0.7883 |
| Cora mirror variant | EC | 6 | 0.0876 | 0.0206–0.1569 |
| Cora mirror variant | BFS | 6 | 0.0875 | 0.0206–0.1564 |
| Cora mirror variant | DFS | 6 | 0.0876 | 0.0206–0.1567 |
| Cora mirror variant | Hybrid | 6 | 0.0876 | 0.0206–0.1567 |

Table 2. Each setting first averages fixed-budget PR across ten budgets. Medians and ranges summarize those setting-level averages. The settings and budgets are correlated deterministic conditions, not independent sampling replicates.

The sweep confirms that candidate construction matters. For Abt–Buy with 3-grams and k=10, bilateral indexing raises candidate recall from 0.9870 to 0.9954 while expanding the candidate graph from 10,760 to 14,808 edges. The trade-off includes more candidate and scheduling work; it is not an isolated improvement in a scheduling rule. On Cora, increasing k from one to five to ten raises candidate recall from 0.0208 to 0.0894 to 0.1609. At k=10, using 5-grams instead yields 0.1590 and does not remove the candidate ceiling.

<!-- pagebreak -->

![Figure 2. Candidate-generation sensitivity. Rows are datasets; columns are 3-gram and 5-gram representations. Linkage lines distinguish indexing direction. Cora uses one shared index and undirected top-k union. The vertical scale is shared so that the low Cora ceiling remains visible.](figures/candidates.png)

Figure 2. Candidate-generation sensitivity. Rows are datasets; columns are 3-gram and 5-gram representations. Linkage lines distinguish indexing direction. Cora uses one shared index and undirected top-k union. The vertical scale is shared so that the low Cora ceiling remains visible.

<!-- pagebreak -->

<!-- pagebreak -->

![Figure 3. Scheduling sensitivity. Each dot is one predeclared setting's mean fixed-budget PR across ten budgets; the black segment is the median across settings. D1 and D2 have 18 settings each; Cora has six. These dots are not independent repeats, and the median segments are not confidence intervals.](figures/scheduling.png)

Figure 3. Scheduling sensitivity. Each dot is one predeclared setting's mean fixed-budget PR across ten budgets; the black segment is the median across settings. D1 and D2 have 18 settings each; Cora has six. These dots are not independent repeats, and the median segments are not confidence intervals.

<!-- pagebreak -->

### 5.3 Resource measurements

| Dataset | Stage | Median ms | Observed ms range | Peak RSS MiB |
| --- | --- | --- | --- | --- |
| Restaurants (D1) | candidates | 65.91 | 57.53–69.17 | 30.70 |
| Restaurants (D1) | EC | 1.53 | 1.48–1.56 | 19.91 |
| Restaurants (D1) | BFS | 1.88 | 1.78–1.91 | 19.83 |
| Restaurants (D1) | DFS | 1.76 | 1.67–2.05 | 19.83 |
| Restaurants (D1) | Hybrid | 1.91 | 1.76–1.96 | 19.75 |
| Abt–Buy (D2) | candidates | 983.20 | 933.24–1602.63 | 83.11 |
| Abt–Buy (D2) | EC | 5.13 | 4.84–5.66 | 23.84 |
| Abt–Buy (D2) | BFS | 8.16 | 7.96–10.21 | 24.75 |
| Abt–Buy (D2) | DFS | 7.29 | 7.13–8.63 | 24.59 |
| Abt–Buy (D2) | Hybrid | 7.39 | 7.28–8.00 | 24.75 |
| Cora mirror variant | candidates | 8305.94 | 6841.10–10154.13 | 73.62 |
| Cora mirror variant | EC | 13.70 | 13.26–14.99 | 27.34 |
| Cora mirror variant | BFS | 23.52 | 21.97–25.43 | 28.58 |
| Cora mirror variant | DFS | 20.15 | 19.90–22.60 | 28.48 |
| Cora mirror variant | Hybrid | 21.76 | 20.45–23.82 | 28.59 |

Table 3. Five fresh-process trials per row. Time is measured stage work only. Memory is median full-worker lifetime peak RSS, including interpreter and input loading; it is not additional memory allocated solely by the algorithm. Complete raw ranges and standard deviations are retained in the result CSVs.

On this machine and fixed baseline, candidate generation dominates measured stage time: median construction takes about 66 ms on Restaurants, 983 ms on Abt–Buy, and 8.31 seconds on Cora. Median scheduler times range from about 1.5–1.9 ms, 5.1–8.2 ms, and 13.7–23.5 ms respectively. Changing a scheduler can alter early recall substantially even when its own time is small; total preprocessing cost still has to be considered.

<!-- pagebreak -->

![Figure 4. Resource measurements for the fixed baseline. Left: measured stage duration on a logarithmic scale, excluding input loading and worker startup. Right: whole-worker lifetime peak RSS including interpreter and inputs. Markers are medians; whiskers are observed minima and maxima across five trials. Candidate and scheduling workers have different input baselines.](figures/resources.png)

Figure 4. Resource measurements for the fixed baseline. Left: measured stage duration on a logarithmic scale, excluding input loading and worker startup. Right: whole-worker lifetime peak RSS including interpreter and inputs. Markers are medians; whiskers are observed minima and maxima across five trials. Candidate and scheduling workers have different input baselines.

<!-- pagebreak -->

## 6. Comparison with the original study

Maciejewski et al. (2025, Section 7.3) report strong Join-family BFS results on D2 and a different best-method ordering on D1, using per-scheduler selected configurations. Their overall best Join workflow uses character 5-grams, TF-IDF, Euclidean similarity, and five neighbors. Our controlled cosine pipeline asks a narrower question. It does not reproduce the original parameter search, all workflow families, model-based comparisons, or exact figures.

Under the fixed baseline, Hybrid attains greater first-budget PR than BFS on D2, and DFS performs poorly on D1 at k=10. Comparability with the published experiments depends on input versions, IDF smoothing, similarity function, indexing context, tie handling, Hybrid specification, AUC integration, and the historical dependency revision. The baseline results characterize scheduler behavior under the controlled configuration.

### 6.1 Table 5 replay across three datasets

We replayed the published EC, BFS, DFS, and Hybrid Join configurations on D1, D2, and D4 (Maciejewski, 2025). We preserved each workflow’s settings and the driver’s default selection of all fields. For D4, the author driver’s default CSV parser fails on literal quotes in our environment. Using the configured percent delimiter and treating quotes as text preserved all 2,616 and 2,294 records and 2,224 labeled pairs.

| Dataset | Largest AUC gap (pp) | Same leaders |
| --- | --- | --- |
| Restaurants | 5.71 | 6/10 |
| Abt–Buy | 0.34 | 9/10 |
| DBLP–ACM | 0.27 | 10/10 |

Table 4. Maximum absolute pyJedAI AUC difference across four workflows and ten budgets, in percentage points. The last column counts budgets with the same set of leading schedulers, including ties.

Abt–Buy and DBLP–ACM came close to the published curves. Restaurants showed larger gaps and fewer agreeing budget winners. These results cover three linkage datasets under published Join configurations.

A controlled check gives both schedulers identical candidates, weights, and left-side neighborhoods. BFS agrees at all 11,967 Restaurants positions and all 7,371 Abt–Buy positions. DBLP–ACM BFS agrees at 17,051 of 17,061. The ten remaining positions have the same true-match indicators, so all ten recall and AUC values are identical.

Hybrid differs in its first round. The pinned library visits nodes by average weight, while our Hybrid sorts the best edges globally, following Maciejewski et al. (2025, Section 6). On shared Abt–Buy neighborhoods, both versions reach the same first-budget recall. The global sort finds matches earlier and gains 2.82 percentage points of AUC in that setting.

### 6.2 Limitations

The controlled evaluation covers two linkage datasets and a Cora mirror. The Table 5 replay covers three linkage datasets. Both use ideal verification, so their curves do not measure errors from a learned matcher. The small parameter grid does not establish an optimal method, and no held-out strategy selector is trained. Resource observations depend on this workstation and background load. Full-worker RSS is not incremental algorithm memory, and all resource timers are measured at the maximum configured budget rather than separately at every budget.

The inspected mirror has an Apache-2.0 software license, but a dataset-specific redistribution license was not identified. Raw benchmark data are therefore not bundled in the repository. The Cora mirror has 1,879 records and 62,891 positive pairs, compared with 1,878 and 62,892 in the original paper’s Table 2. The paper’s exact labels and historical dependency versions remain unverified. The resource measurements characterize execution on the tested Mac.

## 7. Discussion and conclusions

Candidate recall and scheduling effectiveness impose distinct limits on early match discovery. Restaurants retains all true pairs in the fixed baseline, yet ambiguous candidates dominate the early ordering. Cora loses most true pairs during candidate generation, which caps recall for every scheduler. Progressive recall curves are best interpreted alongside the candidate-recall ceiling.

The source audit identifies two implementation details that affect comparability. The pinned AUC routine differs from the fixed-budget metric in its denominator and treatment of candidate exhaustion. The pinned Hybrid routine also orders its first round differently from the description in the original paper. The reported comparisons use the metric and ordering convention appropriate to each experiment.

The three-dataset replay closely matches the published Join results on Abt–Buy and DBLP–ACM, while Restaurants shows larger differences. Reproducibility relies on versioned inputs, deterministic ordering, and explicit measurement boundaries. Repeated resource trials characterize execution variability for the tested configurations.

## 8. Reproducibility and artifact availability

An independent source tree and fresh virtual environment with no installed packages or pip passed 29 tests, re-prepared checksum-verified cached inputs, and reproduced all 120 fixed-baseline quality rows. The full check additionally reproduced 1,680 grid rows and completed 75 resource jobs with matching output signatures. The maximum grid quality difference was 0.0e+00. Timing and RSS values are not required to match across repetitions.

The report figures were generated in a separate Python 3.12 environment with pinned plotting dependencies. Benchmark inputs are verified by file length, Git blob identifier, and SHA-256 before preparation.

```text
python3 scripts/prepare_benchmarks.py --download
PYTHONPATH=src python3 -m unittest discover -s tests -v
python3 scripts/verify_reference.py
python3 scripts/run_sweep.py
python3 scripts/benchmark_resources.py
python3 scripts/verify_reproduction.py --full
```

The repository contains the replication code, configurations, result tables, and instructions for obtaining the pinned inputs and regenerating the figures. Result CSVs and input manifests record the measured outputs and their provenance.

Replication repository: https://github.com/kelvinhh/progressive_entity_matching

<!-- pagebreak -->

## Author information and contributions

| Name | Student number | Undergraduate major |
| --- | --- | --- |
| PAN Haonian | 60029039 | Mathematics |
| WANG Yashi | 60926887 | Network Engineering |
| LIN Zhijian | 60506371 | Electronic Business |
| LI Yihui | 60451042 | Mathematics and Applied Mathematics |
| SHEN Tao | 60797526 | Computer Science |

| Author | Contribution |
| --- | --- |
| PAN Haonian | System architecture and candidate-generation pipeline: protocol design, CSV ingestion and text normalization (src/pem/data.py), sparse character n-gram TF-IDF cosine top-k join (src/pem/candidates.py), linkage/deduplication support, and unit tests. |
| WANG Yashi | Core scheduling and evaluation algorithms: independent implementation of EC, BFS, DFS, and Hybrid schedulers (src/pem/scheduling.py), fixed-budget progressive recall and pyJedAI-compatible AUC evaluators (src/pem/evaluation.py), and the core correctness test suite (tests/test_core.py). |
| LIN Zhijian | Benchmark pipeline and reference component audit: checksum-pinned dataset acquisition and conversion (scripts/prepare_benchmarks.py, configs/benchmark_sources.json), reference verification (scripts/verify_reference.py), and executable component audit against pinned pyJedAI (scripts/audit_reference.py). |
| LI Yihui | Experimental evaluation and Table 5 workflow replay: experiment runner (scripts/run_experiment.py), 42-setting parameter sensitivity sweep (scripts/run_sweep.py), three-dataset Table 5 Join workflow replay and alignment analysis (results/table5_comparison/), result summarization, and effectiveness figures (scripts/plot_results.py). |
| SHEN Tao | Resource profiling and reproducibility checks: isolated subprocess runtime/RSS benchmarking (scripts/benchmark_resources.py), clean-environment reproduction verification (scripts/verify_reproduction.py), and provenance/delivery checks (src/pem/provenance.py, report/check_delivery.py). |

## References

AI Team – University of Athens. (2026). *pyJedAI* (Commit eb44609) [Computer software]. GitHub. <https://github.com/AI-team-UoA/pyJedAI/tree/eb446095f921af3207bbefd570cc65e818194419>

Maciejewski, J. (2025). *PER-Design-Space-Exploration* (Commit 09eeb4a) [Computer software]. GitHub. <https://github.com/JacobMaciejewski/PER-Design-Space-Exploration/tree/09eeb4a27dacf41eb6db11d9ae898b4ac3e17bbd>

Maciejewski, J., Nikoletos, K., Papadakis, G., & Velegrakis, Y. (2025). Progressive entity matching: A design space exploration. *Proceedings of the ACM on Management of Data*, *3*(1), Article 65. <https://doi.org/10.1145/3709715>
