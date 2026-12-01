# Presentation Script (presentation/DSC5003-presentation.pptx)

15 slides, 5 presenters, about 11 minutes total (about 2 minutes per person).
Spoken lines are suggestions in English; rephrase freely. Slide numbers refer
to the deck. Handover lines are marked ▶.

## Assignment overview

| Presenter | Slides | Content | Time |
| --- | --- | --- | --- |
| Yihui Li | 1-2 | Title, team, outline | 0:00-1:00 |
| Pan Haonian | 3-6 | Background, paper design space, scope, candidate generation | 1:00-3:30 |
| WANG Yashi | 7-8 | Scheduling algorithms, correctness validation | 3:30-5:30 |
| LIN Zhijian | 9-10 | Datasets, benchmark preparation, reference audit | 5:30-7:15 |
| Tao Shen | 11-13 | Baseline results, sensitivity sweep, resources | 7:15-9:45 |
| Yihui Li | 14-15 | Comparison, limitations, lessons, conclusion | 9:45-11:00 |

---

## Yihui Li - Slide 1 (title, ~30 s)

> Good morning. We are the DSC-5003 Track 2 group, and our project is a
> focused replication of "Progressive Entity Matching: A Design Space
> Exploration", published at SIGMOD 2025. Our members are Pan Haonian, Wang
> Yashi, Lin Zhijian, Tao Shen, and myself, Yihui Li, all from Data Science.

## Yihui Li - Slide 2 (outline, ~30 s)

> Here is the roadmap. Pan will introduce the problem and the paper, and our
> candidate generation. Wang Yashi presents the scheduling algorithms and how
> we validated correctness. Lin explains the datasets and the reference audit.
> Tao Shen walks through the experimental results, and I will close with the
> comparison, limitations, and lessons.

▶ "Pan, over to you."

---

## Pan Haonian - Slide 3 (background, ~45 s)

> Entity matching finds records that refer to the same real-world entity - for
> example, two product listings from different shops. Comparing every possible
> pair is quadratic and far too expensive, so progressive entity matching
> returns matches continuously and tries to put the true matches first.
>
> The question we study is simple: given a limited comparison budget, how many
> true matches can we discover before the budget runs out?

## Pan Haonian - Slide 4 (paper design space, ~45 s)

> The paper organizes progressive matching into four stages. Filtering selects
> candidate pairs, weighting scores them, scheduling decides the comparison
> order, and matching verifies pairs. The contribution is this design-space
> framework plus a large experimental exploration across 18 datasets.
>
> We replicate a focused corner of it: one Join-family candidate generator and
> the four static scheduling strategies.

## Pan Haonian - Slide 5 (scope, ~30 s)

> To make the comparison controlled, all four schedulers receive identical
> candidates and weights in each configuration. Ground-truth labels simulate a
> perfect verifier, exactly as in the paper, so we measure ordering quality
> rather than errors of a learned matcher. Neural embeddings, learned
> verification, and streaming are out of scope.

## Pan Haonian - Slide 6 (candidate generation, ~45 s)

> Our pipeline normalizes text, extracts character 3- or 5-grams, weights them
> with TF-IDF over the joint corpus, and scores pairs by cosine similarity
> using an inverted index. Each query keeps its top-k neighbors, which keeps
> the candidate graph sparse. Everything is Python standard library, so the
> code runs anywhere.

▶ "Now Wang Yashi will show how we order these candidates."

---

## WANG Yashi - Slide 7 (scheduling, ~1 min)

> We implemented the paper's four static schedulers. EC simply sorts all edges
> by weight and takes the budget prefix. DFS and BFS first rank nodes by mean
> incident-edge weight; DFS then exhausts one neighborhood before moving on,
> while BFS emits one edge per node per round. Hybrid first emits the best edge
> of every node, in global order, then continues in node-mean order.
>
> Note that BFS and DFS here schedule candidate neighborhoods - they are not
> graph traversal algorithms, and the ranking is static.

## WANG Yashi - Slide 8 (correctness, ~1 min)

> Correctness was checked three ways. First, 29 unit tests cover hand-computed
> orders, budget prefixes, tie handling, and duplicate removal, and compare
> the sparse join against an exhaustive cosine computation. Second, our AUC
> metric was verified against the actual pinned pyJedAI implementation in 40
> cases. Third, an executable audit compared 1,888 strategy and budget cases.
>
> That audit found a real discrepancy: the paper's Hybrid emits each node's
> best edge in global order, while the pinned library emits them in node-mean
> order. We kept the paper's specification and documented the difference.

▶ "Lin will now explain the data we used."

---

## LIN Zhijian - Slide 9 (datasets, ~1 min)

> We evaluated on three labeled datasets. Restaurants and Abt-Buy match the
> paper's record and true-pair counts exactly. Cora is a documented mirror
> variant: our copy has 1,879 records and 62,891 positive pairs, while the
> paper reports 1,878 and 62,892, so we label it as a variant instead of
> pretending it matches.
>
> All inputs are pinned to a specific pyJedAI commit and checksum-verified
> before conversion. Budgets follow the paper: B equals one to ten times the
> number of true pairs.

## LIN Zhijian - Slide 10 (reference audit, ~45 s)

> We never copied reference code into our core; it is used only in
> checksum-verified comparison scripts. With aligned ID ordering, EC, BFS, and
> DFS match the full Restaurants and Abt-Buy sequences of the reference
> implementation; the Cora difference is understood and documented. Raw data
> stays out of version control, but the acquisition script is fully
> reproducible.

▶ "Tao Shen will present the results."

---

## Tao Shen - Slide 11 (baseline, ~1 min)

> Here is the fixed baseline: recall at a budget equal to all true pairs. On
> Abt-Buy, ordering clearly matters - BFS and Hybrid find 84.76 percent of all
> matches after 1,076 comparisons, while EC finds 63.85 percent and DFS only
> 9.94 percent.
>
> The other two datasets show the opposite failure modes. Restaurants keeps
> every true pair as a candidate, but its ordering is poor because 78 of the
> first 89 pairs share cosine above 0.999999 - high similarity does not imply
> identity. Cora keeps only 16 percent of true pairs as candidates, so no
> scheduler can recover the rest.

## Tao Shen - Slide 12 (sweep, ~1 min)

> The 42-setting grid varies n-gram length, k, and indexing direction. On
> Abt-Buy, bilateral indexing raises candidate recall from 98.7 to 99.5
> percent. On Cora, increasing k from one to five to ten raises candidate
> recall from 2.1 to 8.9 to 16.1 percent - the candidate ceiling, not the
> scheduler, is the bottleneck. Every setting is reported; no label-tuned
> setting is presented as independently validated.

## Tao Shen - Slide 13 (resources, ~45 s)

> Resource measurements use five fresh processes per stage. Candidate
> generation dominates: about 66 milliseconds on Restaurants, 983 on Abt-Buy,
> and 8.3 seconds on Cora. Schedulers take only milliseconds. Changing the
> scheduler can change early recall substantially even when its own runtime is
> small - but the preprocessing cost still has to be paid.

▶ "Yihui will summarize how this compares with the paper."

---

## Yihui Li - Slide 14 (comparison & limitations, ~45 s)

> The paper's Section 7.3 also reports strong Join-family BFS results on
> Abt-Buy, and a different best method on Restaurants. Our qualitative
> behavior is compatible, but we do not claim exact numerical reproduction:
> input versions, similarity functions, tie handling, and the Hybrid
> specification all differ. Our findings are bounded to three datasets, a
> perfect oracle, and one machine.

## Yihui Li - Slide 15 (lessons & conclusion, ~45 s)

> Three lessons. First, always separate candidate recall from scheduling
> quality - Restaurants and Cora fail in opposite ways. Second, a metric name
> does not guarantee the same integration convention; check the actual code.
> Third, reproducibility needs pinned inputs and deterministic tie-breaking.
> A fresh clean-environment rerun reproduced all 1,680 grid rows and 75
> resource jobs exactly. The code and full report are on GitHub at the link
> shown. Thank you - questions are welcome.
