# Presentation script

14 slides, five presenters, and a **7:00 rehearsal target** (within the
course's 5–8 minute window; 873 spoken words at ~125 words/min including slide
transitions and four handovers). All five presenters stay within **1:25**
(`1:25` each for the first four presenters, `1:20` for the closing segment).
The standalone roadmap slide was removed; section headers track progress across
the presentation.

## Presenter schedule

| Presenter | Slides | Topic | Time | Duration |
| --- | --- | --- | --- | --- |
| PAN Haonian | 1–5 | Paper, scope, and candidate generation | 0:00–1:25 | 1:25 |
| WANG Yashi | 6–7 | Scheduling and correctness checks | 1:25–2:50 | 1:25 |
| LIN Zhijian | 8–10 | Datasets, reference audit, and baseline results | 2:50–4:15 | 1:25 |
| LI Yihui | 11–12 | Sensitivity sweep and Table 5 replay | 4:15–5:40 | 1:25 |
| SHEN Tao | 13–14 | Runtime, memory, and conclusions | 5:40–7:00 | 1:20 |

---

## PAN Haonian - Slide 1: Progressive Entity Matching (0:00-0:15, 15 s)

**On slide:** Classic academic cover title, SIGMOD 2025 citation, five group members with student IDs, and bottom summary bar (`3 + 1 Benchmarks`, `4 Static Schedulers`, `42-Setting Grid + Table 5 Replay`, `Clean-Env Error: 0.0`).

> Good morning. I'm PAN Haonian. Our team independently implemented part of
> the SIGMOD 2025 paper Progressive Entity Matching: A Design Space
> Exploration, and tested whether we could recover its scheduling results.

## PAN Haonian - Slide 2: Background & Problem Statement (0:15-0:35, 20 s)

**On slide:** Left 3 numbered concepts (Entity Matching, Quadratic Bottleneck, Progressive Entity Matching) + right highlighted Research Question box (`Recall@B`, `PR@B`).

> Entity matching finds records that describe the same thing, such as two
> listings for the same product. Comparing every possible pair is expensive.
> Progressive matching checks promising pairs first so we can still find
> useful matches if the comparison budget runs out.

## PAN Haonian - Slide 3: Paper Design Space (SIGMOD 2025) (0:35-0:50, 15 s)

**On slide:** 4-stage pipeline flow (`Filtering -> Weighting -> Scheduling -> Matching`, with Stage 3 highlighted in crimson) + bottom contribution & replication focus box.

> The paper defines four stages: filtering selects candidate pairs, weighting
> scores them, scheduling orders them, and matching verifies them. We changed
> one stage at a time where possible to isolate what drives performance.

## PAN Haonian - Slide 4: Controlled Replication Scope (0:50-1:05, 15 s)

**On slide:** Clean 2-column In-Scope vs. Out-of-Scope contrast + highlighted bottom rationale strip.

> We focus on joins and four static schedulers under an oracle verifier, with
> identical candidates per baseline. Recall tracks matches found by budget B,
> and progressive recall rewards finding them earlier.

## PAN Haonian - Slide 5: Candidate Generation & Weighting (1:05-1:25, 20 s)

**On slide:** 4-step top strip (`Normalize -> Char n-grams -> TF-IDF Cosine -> Top-k Pruning`), linkage/dedup notes, and academic weighting equations box.

> We normalize text, extract character n-grams, and compute TF-IDF cosine via
> a sparse index before keeping top neighbors. Bilateral joins take both
> directions; deduplication drops self-pairs and keeps each pair once.

▶ "Now WANG Yashi will cover scheduling and verification."

---

## WANG Yashi - Slide 6: Static Scheduling Algorithms (1:25-2:10, 45 s)

**On slide:** 4-row booktabs scheduling table (`EC`, `DFS`, `BFS`, `Hybrid` + complexity) + 2 clarification boxes (not graph traversal; static without feedback).

> EC ranks every candidate edge globally by weight. DFS and BFS both start by
> ranking nodes by their average incident edge weight, so these are
> pre-weighted neighborhood schedules rather than unweighted graph traversals.
> DFS exhausts one neighborhood before moving to the next, while BFS takes one
> edge per node each round so more neighborhoods get an early turn. Hybrid
> first gathers the strongest edge from every node, sorts those edges
> globally, and then visits the remaining edges in node-mean order. All four
> schedules are static with deterministic tie-breaking, so verification
> outcomes never change the order.

## WANG Yashi - Slide 7: Correctness & Reference Verification (2:10-2:50, 40 s)

**On slide:** 3 KPI blocks (`29` unit tests, `40` AUC cases `< 1e-12`, `1,888` audit cases) + crimson Key Audit Finding box on Hybrid.

> We verified correctness in three layers. Twenty-nine unit tests check
> hand-computed orders, budget prefixes, deterministic ties, duplicates, and
> sparse-versus-exhaustive joins. Forty AUC cases match pinned pyJedAI
> within 1e-12, since different integration rules change curve scores.
> Finally, 1,888 audit cases across 100 random and three real graphs showed
> pyJedAI's Hybrid emits first-round best edges in node-mean order rather than
> sorting them globally. We kept the paper's exact rule, measured the impact,
> and documented the divergence.

▶ "LIN Zhijian will cover datasets, audit, and baseline results next."

---

## LIN Zhijian - Slide 8: Datasets & Benchmark Preparation (2:50-3:20, 30 s)

**On slide:** 3-dataset booktabs table (D1 and D2 count-aligned in green; Cora variant highlighted in crimson) + Input Pinning & Budget Protocol (`B = i x |ground truth|`).

> We used Restaurants, Abt-Buy, and a Cora mirror variant. Restaurants and
> Abt-Buy match the published record and true-pair counts, while Cora differs
> slightly and is labeled separately. File hashes pin the exact inputs before
> conversion. Following the paper, we evaluate ten budgets from one to ten
> times the ground-truth pair count. The Table 5 replay uses the authors'
> three linkage datasets directly.

## LIN Zhijian - Slide 9: Reference Audit & Provenance (3:20-3:45, 25 s)

**On slide:** Clean 2x2 grid (Clean-Room Boundary, Component Alignment, Two Distinct Audit Questions, Reproducible Acquisition) + bottom provenance summary box.

> Our first audit fed shared local scores to both implementations. With IDs
> aligned, EC, BFS, and DFS matched Restaurants and Abt-Buy identically, while
> Cora differs in neighborhood construction. In the follow-up replay, the
> authors' code generates candidates with pinned hashes, separating scheduling
> alignment from workflow reproduction.

## LIN Zhijian - Slide 10: Fixed-Baseline Results (Recall@B = |Truth|) (3:45-4:15, 30 s)

**On slide:** Booktabs Baseline Recall@B table (highlighting D2 `0.8476` in green and DFS lows in crimson) + 3 dataset diagnostic columns.

> At budget equal to the true-pair count, Abt-Buy BFS and Hybrid reach 84.76
> percent recall, ahead of EC at 63.85 and DFS at 9.94 percent. Restaurants
> fails on ordering: all true pairs survive, but early pairs tie near cosine
> 1.0. Cora fails on candidates: only 16.09 percent of true pairs reach the
> scheduler.

▶ "LI Yihui will cover the sweep and Table 5 replay."

---

## LI Yihui - Slide 11: Sensitivity Sweep Across 42 Settings (4:15-4:55, 40 s)

**On slide:** Full-width `scheduling_sensitivity.png` scatter plot + 3 bottom takeaway columns (Grid Coverage, Candidate Leverage, Reporting Discipline).

> The sweep compares 42 configurations. We vary the n-gram length, how many
> neighbors we keep, and the indexing direction. On Abt-Buy, bilateral
> indexing raises candidate recall from 98.70 to 99.54 percent in the three-
> gram, top-ten setting. It also increases the number of pairs to consider. On
> Cora, increasing the number of neighbors from one to ten raises the
> candidate ceiling from about two to sixteen percent. Each dot is a parameter
> setting, so the spread shows sensitivity to those choices.

## LI Yihui - Slide 12: Table 5 Replay Across Three Datasets (4:55-5:40, 45 s)

**On slide:** Booktabs table of largest AUC gap and leader agreement across three datasets + green BFS and crimson Hybrid shared-candidate summary boxes.

> We replayed all four published Join configurations on three datasets. On
> Abt-Buy and DBLP-ACM, the largest AUC gaps stay below half a percentage
> point, while Restaurants differs by up to 5.71 points. Only DBLP-ACM matches
> published leaders across all ten budgets.
>
> On shared candidates, BFS matches Restaurants and Abt-Buy exactly, and
> differs at ten DBLP-ACM positions with identical recall and AUC. For Hybrid,
> the reference visits nodes by average weight, whereas our version follows
> Section Six and sorts the strongest edges globally, explaining the
> divergence.

**Sources:** Paper §§6–7 and Table 5. results/table5_comparison/summary.csv and alignment.csv.

▶ "SHEN Tao will close with runtime, memory, and conclusions."

---

## SHEN Tao - Slide 13: Runtime & Memory Profiling (5:40-6:20, 40 s)

**On slide:** Left `resource_comparison.png` (log-scale runtime + peak RSS) + right 3 metric blocks (`66 ms / 983 ms / 8.31 s` vs. `1.5-23.5 ms`).

> For runtime and memory, we ran five fresh isolated processes per stage in
> randomized order and verified matching output signatures. Candidate
> generation dominates both wall time and peak memory, taking 66 milliseconds
> on Restaurants, 983 milliseconds on Abt-Buy, and 8.31 seconds on Cora. By
> contrast, all four schedulers finish in 1.5 to 23.5 milliseconds, so
> switching scheduling strategies adds negligible overhead once candidates
> exist. Note the two measurement boundaries: the stage timer excludes input
> loading, while peak resident memory covers the full worker lifetime.

## SHEN Tao - Slide 14: Conclusions & Key Takeaways (6:20-7:00, 40 s)

**On slide:** 3 numbered takeaways (`01`, `02`, `03`) + clean-environment reproduction summary box & GitHub link.

> Three takeaways close our study. First, separate candidate coverage from
> scheduling quality, as Restaurants and Cora fail in opposite ways. Second,
> verify rules in code rather than names, since labels like AUC and Hybrid can
> hide different definitions. Third, engineer for reproducibility with pinned
> hashes, explicit timing boundaries, and bounded claims. Our clean rerun
> reproduced 120 baseline rows, 1,680 grid rows, and 75 resource jobs with
> zero error. The Table 5 replay covers four Join settings on three datasets
> only. Code and report are on GitHub. Thank you!
