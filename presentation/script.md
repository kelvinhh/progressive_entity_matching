# Presentation script

15 slides, five presenters, and a **9:00 rehearsal target**. The slots include
slide transitions and four handovers. Rehearse with the deck and keep the
recording within the course's 8–10 minute window.

## Presenter schedule

| Presenter | Slides | Topic | Time | Duration |
| --- | --- | --- | --- | --- |
| PAN Haonian | 1–6 | Paper, scope, and candidate generation | 0:00–2:00 | 2:00 |
| WANG Yashi | 7–8 | Scheduling and correctness checks | 2:00–3:35 | 1:35 |
| LIN Zhijian | 9–10 | Datasets and reference audit | 3:35–5:10 | 1:35 |
| SHEN Tao | 11–12 | Baseline and sensitivity results | 5:10–6:40 | 1:30 |
| LI Yihui | 13–15 | Resources, Table 5 replay, and conclusions | 6:40–9:00 | 2:20 |

---

## PAN Haonian - Slide 1: Progressive Entity Matching (0:00-0:16, 16 s)

**On slide:** Cover title, paper citation (SIGMOD 2025), terminal summary card (`3 benchmarks`, `4 schedulers`, `42 settings`, `0.0 diff`), and team list.

> Good morning. I'm PAN Haonian. Our team independently implemented part of
> the SIGMOD 2025 paper Progressive Entity Matching: A Design Space
> Exploration. We tested whether we could recover its scheduling results.

## PAN Haonian - Slide 2: Presentation Roadmap (0:16-0:30, 14 s)

**On slide:** 7-row roadmap table mapping sections `01-07` to presenters and slide numbers, plus the `9:00 rehearsal target` summary strip.

> I'll introduce the pipeline. Wang covers scheduling, Lin explains the
> datasets, Tao presents the results, and Yihui closes with the direct Abt-Buy
> replay.

## PAN Haonian - Slide 3: Background & Problem Statement (0:30-0:52, 22 s)

**On slide:** Left 3 concept cards (Entity Matching, Quadratic Bottleneck, Progressive Matching) + right Core Question card (`Recall@B`, `PR@B`).

> Entity matching finds records that describe the same thing, such as two
> listings for the same product. Comparing every possible pair is expensive.
> Progressive matching checks promising pairs first so we can still find
> useful matches if the comparison budget runs out.

## PAN Haonian - Slide 4: Paper Design Space (SIGMOD 2025) (0:52-1:14, 22 s)

**On slide:** 4-stage pipeline flow (`Filtering -> Weighting -> Scheduling -> Matching`) + bottom contribution & replication focus banner.

> The paper splits the task into four stages. Filtering selects candidate
> pairs. Weighting scores them. Scheduling decides which to compare first.
> Matching verifies each pair. We changed one stage at a time where possible,
> so we could see which choices affected the result.

## PAN Haonian - Slide 5: Controlled Replication Scope (1:14-1:36, 22 s)

**On slide:** Left In-Scope card vs. right Out-of-Scope card + bottom rationale banner.

> We focus on joins and four static schedulers. Every scheduler receives the
> same candidates in our controlled baseline, and labels simulate a perfect
> verifier. Recall measures how many matches we find by a given budget.
> Progressive recall also rewards finding those matches earlier.

## PAN Haonian - Slide 6: Candidate Generation & Weighting (1:36-2:00, 24 s)

**On slide:** 4-step pipeline (`Normalize -> Character n-grams -> TF-IDF Cosine -> Top-k Pruning`), linkage/dedup details card, and dark weighting formulas card.

> We normalize the text, extract character n-grams, and compute TF-IDF cosine
> scores. A sparse index finds overlapping profiles before we keep the top
> neighbors. In a bilateral join we take the union of both directions. For
> deduplication, we remove self-pairs and keep each pair once.

▶ "Now WANG Yashi will cover scheduling and verification."

---

## WANG Yashi - Slide 7: Static Scheduling Algorithms (2:00-2:48, 48 s)

**On slide:** 4-row scheduling comparison table (`EC`, `DFS`, `BFS`, `Hybrid` + complexity) + 2 clarification cards (not graph traversal; static without feedback).

> EC ranks every edge by weight. DFS and BFS both start by ranking nodes by
> the average weight of their incident edges. DFS exhausts one neighborhood
> before moving to the next. BFS takes one edge per node each round, giving
> more neighborhoods an early turn. Hybrid first gathers the strongest edge
> from every node and sorts those edges globally. It then visits the remaining
> edges in node-mean order. These are static schedules, so the order does not
> change after a verification result.

## WANG Yashi - Slide 8: Correctness & Reference Verification (2:48-3:35, 47 s)

**On slide:** 3 KPI cards (`29` unit tests, `40` AUC cases @ `1e-12`, `1,888` audit cases) + amber Hybrid Discrepancy card.

> We tested the ordering in three ways. Twenty-nine unit tests cover hand-
> computed orders, ties, budgets, and duplicates. A shorter comparison budget
> should produce exactly the prefix of the full order. We also checked forty
> AUC cases against the pinned pyJedAI evaluator, since different area
> calculations can give different values for the same curve. Finally, we
> compared reference schedules on random graphs and on shared real candidates.
> Those checks revealed that the library's Hybrid uses a different first
> round.

▶ "Lin will cover datasets and audit next."

---

## LIN Zhijian - Slide 9: Datasets & Benchmark Preparation (3:35-4:22, 47 s)

**On slide:** 3-dataset table (D1 and D2 count-aligned; Cora variant highlighted in amber) + Input Pinning & Budget Protocol (`B = i x |ground truth|`) cards.

> We used Restaurants, Abt-Buy, and a Cora mirror variant. Abt-Buy has 1,076
> records per side and 1,076 true pairs. Restaurants and Abt-Buy match the
> published record and pair counts. Cora differs slightly, so we label it
> separately. Matching counts give us a first check, while file hashes
> identify the exact inputs. We used ten budgets, starting at the ground-truth
> pair count. The later Table 5 replay uses the three linkage datasets directly from the
> authors' artifact.

## LIN Zhijian - Slide 10: Reference Audit & Provenance (4:22-5:10, 48 s)

**On slide:** 2x2 grid (Clean-Room Boundary, Component Alignment, Documented Deviations, Reproducible Acquisition) + dark provenance strip.

> The first audit fed shared, locally generated scores to both
> implementations. With IDs aligned, EC, BFS, and DFS matched the Restaurants
> and Abt-Buy sequences. Cora differs in how the two implementations build
> neighborhoods. For the follow-up, we let the authors' code generate the
> candidates and kept a record of the data and version. These two checks
> answer separate questions. One tests scheduling given the same input. The
> other checks how closely the public workflow can reproduce the published
> results.

▶ "SHEN Tao will now share our results."

---

## SHEN Tao - Slide 11: Fixed-Baseline Results (Recall@B = |Truth|) (5:10-5:53, 43 s)

**On slide:** Baseline Recall@B table (highlighting D2 `0.8476` and DFS lows) + 3 dataset diagnostic cards (Abt-Buy, Restaurants, Cora).

> This is our own baseline at the budget equal to the number of true pairs. On
> Abt-Buy, BFS and Hybrid both reach 84.76 percent recall. EC reaches 63.85
> percent and DFS reaches 9.94 percent. Restaurants illustrates a different
> problem. Every true pair survives filtering, but many early candidates have
> nearly identical similarity scores. Cora has the opposite problem. Only
> 16.09 percent of its true pairs reach the scheduler, so the remaining
> matches cannot be recovered by changing the order.

## SHEN Tao - Slide 12: Sensitivity Sweep Across 42 Settings (5:53-6:40, 47 s)

**On slide:** Full-width `scheduling_sensitivity.png` scatter plot + 3 bottom cards (Grid Coverage, Candidate Leverage, Reporting Discipline).

> The sweep compares 42 configurations. We vary the n-gram length, how many
> neighbors we keep, and the indexing direction. On Abt-Buy, bilateral
> indexing raises candidate recall from 98.70 to 99.54 percent in the three-
> gram, top-ten setting. It also increases the number of pairs to consider. On
> Cora, increasing the number of neighbors from one to ten raises the
> candidate ceiling from about two to sixteen percent. Each dot is a parameter
> setting, so the spread shows sensitivity to those choices.

▶ "Yihui will close with resource measurements and the Table 5 replay."

---

## LI Yihui - Slide 13: Runtime & Memory Profiling (6:40-7:14, 34 s)

**On slide:** Left `resource_comparison.png` (log-scale runtime + peak RSS) + right 3 metric cards (`66 ms / 983 ms / 8.31 s` vs. `1.5-23.5 ms`).

> For runtime and memory, we ran five fresh processes per stage. Candidate
> generation was the largest measured cost, from 66 milliseconds on
> Restaurants to about 8.3 seconds on Cora. The four schedulers took about 1.5
> to 23.5 milliseconds across the datasets. The stage timer excludes input
> loading. Peak resident memory covers the full worker, so these are different
> measurement boundaries.

## LI Yihui - Slide 14: Table 5 Replay Across Three Datasets (7:14-8:23, 69 s)

**On slide:** Largest AUC gap and agreement on leading methods for four published Join configurations per dataset. Shared-candidate BFS and Hybrid checks below.

> We replayed all four published Join configurations on three datasets. In
> Abt-Buy and DBLP-ACM, the largest AUC gaps stayed below half a percentage
> point. Restaurants differs by as much as 5.71 points. DBLP-ACM is also
> the only one where the published leaders match at every budget.
>
> Then we isolated scheduling. BFS matches the full Restaurants and Abt-Buy
> orders on shared candidates. On DBLP-ACM, only ten positions differ, and both
> orders have the same recall and AUC at all budgets. For Hybrid, the
> reference starts in node-average order. Our version sorts the strongest
> edges globally, as described in Section Six. That rule explains why the
> Hybrid orders can differ even when the input is the same.

**Sources:** Paper §§6–7 and Table 5. results/table5_comparison/summary.csv and alignment.csv.

## LI Yihui - Slide 15: Lessons Learned & Conclusion (8:23-9:00, 37 s)

**On slide:** 3 numbered lesson cards (`01`, `02`, `03`) + dark clean-env verification & GitHub closing banner.

> The experiments show why we measure candidate coverage separately from
> scheduling. They also show why a shared method name can hide a different
> ordering or metric. Our clean rerun reproduced 120 baseline rows and 1,680
> grid rows, with matching output signatures for all 75 resource jobs. The
> replay covers four Join configurations on three datasets, and it does not
> establish the same ranking for other workloads. The code, report, and
> reproduction commands are on GitHub. Thank you!
