# Presentation Script (presentation/DSC5003-presentation.pptx)

15 slides, 5 presenters, **7:20 total** (440 seconds, ~130 words/min including slide transitions and 4 smooth handovers, one continuous turn per member).
Lead contributor and architect **Pan Haonian** opens briefly and anchors the problem, design space, and pipeline architecture (`1:40`); the remaining four members share equal `1:25` segments across scheduling, datasets/audit, effectiveness results, and resources/conclusion.
Spoken lines are written in natural English and aligned 1-to-1 with every slide in `DSC5003-presentation.pptx`. Rephrase freely; handover lines are marked with `▶`.

## Assignment overview (Target: 7:20)

| Presenter | Slides | Slide Titles / Content | Time | Duration |
| --- | --- | --- | --- | --- |
| Pan Haonian | 1-6 | Cover, roadmap, background, design space, scope, candidates | 0:00-1:40 | 1:40 |
| WANG Yashi | 7-8 | Static scheduling algorithms, correctness & verification | 1:40-3:05 | 1:25 |
| LIN Zhijian | 9-10 | Datasets & benchmark prep, reference audit & provenance | 3:05-4:30 | 1:25 |
| Tao Shen | 11-12 | Fixed-baseline results, 42-setting sensitivity sweep | 4:30-5:55 | 1:25 |
| Yihui Li | 13-15 | Runtime & memory profiling, comparison, limitations & lessons | 5:55-7:20 | 1:25 |

---

## Pan Haonian - Slide 1: Progressive Entity Matching (0:00-0:12, 12 s)

**On slide:** Cover title, paper citation (SIGMOD 2025), terminal summary card (`3 benchmarks`, `4 schedulers`, `42 settings`, `0.0 diff`), and team list.

> Good morning. I'm Pan Haonian from DSC-5003 Track 2, presenting our group's
> focused replication of SIGMOD 2025's "Progressive Entity Matching: A Design
> Space Exploration."

## Pan Haonian - Slide 2: Presentation Roadmap (0:12-0:22, 10 s)

**On slide:** 7-row roadmap table mapping sections `01-07` to presenters and slide numbers, plus the `7:20 total` summary strip.

> Briefly: I'll cover the problem and pipeline; Wang Yashi, scheduling and
> verification; Lin, datasets and audit; Tao Shen, results; and Yihui,
> resources and takeaways.

## Pan Haonian - Slide 3: Background & Problem Statement (0:22-0:40, 18 s)

**On slide:** Left 3 concept cards (Entity Matching, Quadratic Bottleneck, Progressive Matching) + right Core Question card (`Recall@B`, `PR@B`).

> Entity matching identifies records of the same real-world entity. All-pairs
> comparison is quadratic, so progressive matching prioritizes promising pairs
> first. Core question: how many true matches can we find before our budget
> runs out?

## Pan Haonian - Slide 4: Paper Design Space (SIGMOD 2025) (0:40-0:58, 18 s)

**On slide:** 4-stage pipeline flow (`Filtering -> Weighting -> Scheduling -> Matching`) + bottom contribution & replication focus banner.

> The paper defines four stages - filtering, weighting, scheduling, and
> matching - evaluated across 18 datasets. We replicate a controlled
> Join-family pipeline for stages one and two, paired with four static
> schedulers under an oracle verifier.

## Pan Haonian - Slide 5: Controlled Replication Scope (0:58-1:16, 18 s)

**On slide:** Left In-Scope card vs. right Out-of-Scope card + bottom rationale banner.

> Every scheduler receives identical candidates and weights, with ground truth
> as a perfect oracle matching the paper. Neural embeddings, learned matchers,
> blocking or sorting spaces, and streaming stay out of scope to isolate
> scheduling quality.

## Pan Haonian - Slide 6: Candidate Generation & Weighting (1:16-1:40, 24 s)

**On slide:** 4-step pipeline (`Normalize -> Character n-grams -> TF-IDF Cosine -> Top-k Pruning`), linkage/dedup details card, and dark weighting formulas card.

> Our pipeline applies NFKC normalization and case folding, extracts character
> 3- or 5-grams, weights them via smoothed TF-IDF, and scores cosine
> similarity over a sparse inverted index. Keeping top-k positive-overlap
> neighbors runs in pure Python stdlib for linkage and deduplication.

▶ "Now Wang Yashi will cover scheduling and verification."

---

## WANG Yashi - Slide 7: Static Scheduling Algorithms (1:40-2:20, 40 s)

**On slide:** 4-row scheduling comparison table (`EC`, `DFS`, `BFS`, `Hybrid` + complexity) + 2 clarification cards (not graph traversal; static without feedback).

> We implemented all four static schedulers from Section 6. EC sorts all edges
> globally by weight and takes the budget prefix in O(E log E). DFS and BFS
> rank nodes by mean incident-edge weight: DFS exhausts each neighborhood in
> turn, while BFS rotates round-robin, one edge per node per round. Hybrid
> globally sorts every node's best edge first, then continues in node-mean
> order. Importantly, BFS and DFS schedule neighborhoods statically - without
> verification feedback.

## WANG Yashi - Slide 8: Correctness & Reference Verification (2:20-3:05, 45 s)

**On slide:** 3 KPI cards (`29` unit tests, `40` AUC cases @ `1e-12`, `1,888` audit cases) + amber Hybrid Discrepancy card.

> We verified correctness at three levels. First, 29 unit tests check
> hand-computed orders, budgets, ties, duplicates, and sparse joins. Second,
> 40 cases verify our compatible AUC metric directly against pinned pyJedAI
> within 1e-12. Third, an executable audit across 1,888 random and real-graph
> cases found a real discrepancy: paper Hybrid globally sorts each node's best
> edge, whereas pinned pyJedAI emits them in node-mean order. We kept the
> paper's spec and documented the delta.

▶ "Lin will cover datasets and audit next."

---

## LIN Zhijian - Slide 9: Datasets & Benchmark Preparation (3:05-3:45, 40 s)

**On slide:** 3-dataset table (D1, D2 exact matches; Cora variant highlighted in amber) + Input Pinning & Budget Protocol (`B = i x |ground truth|`) cards.

> We evaluate on three labeled benchmarks fetched from a pinned pyJedAI commit
> and verified by byte length, git blob SHA, and SHA-256 before conversion.
> Restaurants has 339 by 2,256 records with 89 true pairs, and Abt-Buy has
> 1,076 per side with 1,076 true pairs - both matching Table 1 exactly. Cora
> has 1,879 records and 62,891 unique pairs versus 1,878 and 62,892 in the
> paper, so we label it transparently as a mirror variant. Budgets scale from
> one to ten times ground truth.

## LIN Zhijian - Slide 10: Reference Audit & Provenance (3:45-4:30, 45 s)

**On slide:** 2x2 grid (Clean-Room Boundary, Component Alignment, Documented Deviations, Reproducible Acquisition) + dark provenance strip.

> We keep a strict clean-room boundary: reference code stays out of core
> modules and runs only in checksum-verified audit scripts. With aligned IDs,
> EC, BFS, and DFS reproduce D1 and D2 sequences identically, while Cora
> differs by design via bidirectional rather than one-sided neighborhoods.
> All deviations - vectorizer path, top-k ties, and string versus numeric IDs
> - are logged. Raw data stays out of Git, and each run records hashes,
> environment, and timing boundaries.

▶ "Tao Shen will now share our results."

---

## Tao Shen - Slide 11: Fixed-Baseline Results (Recall@B = |Truth|) (4:30-5:15, 45 s)

**On slide:** Baseline Recall@B table (highlighting D2 `0.8476` and DFS lows) + 3 dataset diagnostic cards (Abt-Buy, Restaurants, Cora).

> Here is our baseline using character 3-grams and k of 10, at budget B equal
> to the true-pair count. On Abt-Buy, scheduling clearly matters: BFS and
> Hybrid recover 84.76 percent of matches in 1,076 comparisons, far ahead of
> EC at 63.85 and DFS at 9.94 percent. The other datasets show opposite
> failures. Restaurants reaches 100 percent candidate recall, yet early
> ordering fails because 78 of the first 89 pairs exceed 0.999999 cosine. Cora
> caps candidate recall at 16.09 percent, so all schedulers tie there.

## Tao Shen - Slide 12: Sensitivity Sweep Across 42 Settings (5:15-5:55, 40 s)

**On slide:** Full-width `scheduling_sensitivity.png` scatter plot + 3 bottom cards (Grid Coverage, Candidate Leverage, Reporting Discipline).

> Next, we swept 42 settings across 3- and 5-grams, k of 1, 5, and 10, and
> indexing direction - 18 linkage settings each on D1 and D2, plus 6 on Cora.
> Bilateral indexing lifts Abt-Buy candidate recall from 98.70 to 99.54
> percent. On Cora, raising k from 1 to 10 lifts recall from 2.08 to 16.09
> percent; 5-grams cannot remove the cap. All 42 settings are reported without
> label-tuned selection.

▶ "Yihui will close with resources, limitations, and lessons."

---

## Yihui Li - Slide 13: Runtime & Memory Profiling (5:55-6:20, 25 s)

**On slide:** Left `resource_comparison.png` (log-scale runtime + peak RSS) + right 3 metric cards (`66 ms / 983 ms / 8.31 s` vs. `1.5-23.5 ms`).

> For resources, we ran five fresh isolated processes per stage in randomized
> order with verified signatures. Candidate generation dominates runtime: 66
> milliseconds on D1, 983 on D2, and 8.31 seconds on Cora. All four schedulers
> take just 1.5 to 23.5 milliseconds. Stage timers exclude loading, while peak
> RSS covers the full worker lifetime.

## Yihui Li - Slide 14: Comparison with Paper & Limitations (6:20-6:50, 30 s)

**On slide:** Left card (Paper Sec. 7.3 comparison + 7 difference factor tags) + right amber Study Limitations card (4 explicit bounds).

> Qualitatively, our results match Section 7.3: Join-family BFS excels on
> Abt-Buy, while Restaurants differs where the paper tunes per scheduler. We
> do not claim exact numerical reproduction because seven factors differ, from
> dataset versions and IDF smoothing to Hybrid and AUC rules. Scope is bounded
> to three datasets, a perfect oracle, and one machine.

## Yihui Li - Slide 15: Lessons Learned & Conclusion (6:50-7:20, 30 s)

**On slide:** 3 numbered lesson cards (`01`, `02`, `03`) + dark clean-env verification & GitHub closing banner.

> Three takeaways. First, separate candidate recall from scheduling quality -
> Restaurants and Cora fail in opposite ways. Second, verify metric and
> algorithm rules in code, not names. Third, reproducibility demands pinned
> hashes, deterministic ties, and clear boundaries. A clean-env rerun
> reproduced all 120 baseline rows, 1,680 grid rows, and 75 resource jobs with
> zero error. Code and report are on GitHub. Thank you!
