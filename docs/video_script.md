# Video Demonstration Script (5-8 minutes)

Course requirement: a 5-8 minute screencast explaining the replicated paper,
the implementation approach, and the experimental results. Spoken lines below
are in English; they are suggestions - rephrase freely in your own words.
Keep the total within 5-8 minutes. Aim for ~7 minutes.

Recording tips:

- Tool: OBS Studio (free), Zoom, or Loom screen recorder. Record at 1080p.
- Show, don't read: keep the repository, code, and generated figures on screen
  while you talk. Reading a script verbatim sounds robotic.
- Recommended demo order: `report/DSC5003-report.pdf` -> repo README ->
  `src/pem/scheduling.py` (one strategy) -> run one demo command in the terminal
  -> open `results/figures/*.png` -> close with limitations.
- Upload to Google Drive / Dropbox / OneDrive and set sharing to
  "Anyone with the link - Viewer". Test the link in an incognito window.
- After uploading, put the link in `report/team_metadata.json` under
  `"video_url"` and rebuild the report (`report/README.md`).

## Part 1 - Introduction and the paper (0:00-1:00)

**On screen:** title slide with the paper title, authors, venue, and team names.

> Hello. We are Group [X] from DSC-5003, and this is our Track 2 replication
> project. Our team members are Pan Haonian, Wang Yashi, Lin Zhijian, Tao Shen,
> and Yihui Li, all from Data Science.
>
> The paper we replicated is "Progressive Entity Matching: A Design Space
> Exploration" by Maciejewski, Nikoletos, Papadakis, and Velegrakis, published
> at SIGMOD 2025 in the Proceedings of the ACM on Management of Data.
>
> Entity matching finds records that refer to the same real-world entity, for
> example two product listings. Comparing every possible pair is expensive, so
> progressive entity matching orders the comparisons so that true matches are
> discovered as early as possible under a limited budget.
>
> The paper organizes this into four stages: filtering, which generates
> candidate pairs; weighting, which scores them; scheduling, which orders them;
> and matching, which verifies them. Its core question is: how many true
> matches can we find before the comparison budget runs out?

## Part 2 - Implementation approach (1:00-3:00)

**On screen:** repository structure, then `src/pem/candidates.py` and
`src/pem/scheduling.py`.

> We implemented a focused, independent subset of this design space in Python,
> using only the standard library, so it runs anywhere without dependencies.
> The code is on GitHub, at the link shown in the report.
>
> For filtering and weighting, we build a character n-gram inverted index,
> weight terms with TF-IDF, and rank neighbors by cosine similarity. Each query
> keeps its top-k neighbors, which keeps the candidate graph sparse.
>
> For scheduling, we implemented the paper's four static strategies. EC sorts
> all edges globally by weight. DFS and BFS first rank nodes by mean
> incident-edge weight, then DFS exhausts one neighborhood before moving on,
> while BFS emits one edge per node per round. Hybrid first emits the best edge
> of every node and then continues in node-mean order.
>
> During evaluation, ground-truth labels are read only after candidates are
> generated, and they simulate a perfect verifier. This isolates ordering
> quality from errors made by a learned matcher, which matches the paper's
> evaluation setting.

**On screen (optional, ~20 s):** terminal running
`PYTHONPATH=src python3 -m unittest discover -s tests -v`, then the linkage demo.

> Let me show the tests and a demo run. 29 tests check hand-computed strategy
> orders, budget prefixes, duplicate removal, and the sparse join against an
> exhaustive cosine computation. The demos run linkage and deduplication
> end-to-end on small fixtures.

## Part 3 - Correctness validation (3:00-3:50)

**On screen:** `docs/replication_audit.md` or the audit table in the report.

> For correctness we did more than unit tests. We checksum-pinned the reference
> pyJedAI library and compared our AUC metric against its actual implementation
> in 40 cases, and we audited 1,888 strategy/budget cases on 100 random graphs
> plus three real candidate graphs.
>
> This audit found a real discrepancy: the paper's Hybrid first emits each
> neighborhood's best edge in global order, while the pinned library variant
> emits them in node-mean order. We kept the paper's version and documented the
> difference instead of hiding it.

## Part 4 - Experimental results (3:50-5:40)

**On screen:** Figure 1 (`results/figures/baseline_progression.png`), then
Figures 2-4.

> We evaluated on three labeled datasets: Restaurants, Abt-Buy, and a
> documented Cora variant, using the paper's budgets of one to ten times the
> number of true pairs.
>
> On Abt-Buy, ordering clearly matters: after 1,076 comparisons, BFS and
> Hybrid find 84.76 percent of all matches, while EC finds only 63.85 percent
> and DFS 9.94 percent.
>
> Restaurants keeps all true pairs as candidates, yet its early ordering is
> poor because many near-duplicate profiles share similarity above 0.999999 -
> high similarity does not imply identity.
>
> Cora shows the opposite problem: the candidate generator keeps only 16
> percent of the true pairs, so no scheduler can recover the rest. This
> separates candidate recall from scheduling effectiveness.
>
> The full 42-setting grid confirms candidate construction matters: on
> Abt-Buy, bilateral indexing raises candidate recall from 98.7 to 99.5
> percent; on Cora, increasing k from 1 to 10 raises candidate recall from 2
> to 16 percent.
>
> Resource-wise, candidate generation dominates: about 66 milliseconds on
> Restaurants, 983 on Abt-Buy, and 8.3 seconds on Cora, while schedulers take
> only milliseconds.

## Part 5 - Comparison, limitations, conclusion (5:40-7:00)

**On screen:** report Sec. 7 (comparison and limitations), then the repository URL.

> How does this compare with the paper? Its Section 7.3 also reports strong
> BFS results on Abt-Buy in the Join family. Our qualitative behavior is
> compatible, but we do not claim exact numerical reproduction: input versions,
> similarity function, tie handling, and dependency revisions differ, and our
> Cora is a documented mirror variant.
>
> The main lessons: first, always separate candidate recall from ordering
> quality; second, a metric name does not guarantee the same integration
> convention - check the actual code; third, reproducibility needs pinned
> inputs, deterministic tie-breaking, and documented measurement boundaries.
> A fresh clean-environment rerun reproduced all 1,680 grid rows and 75
> resource jobs exactly.
>
> All code, data instructions, and the full report are in our public GitHub
> repository. Thank you.

## Optional bilingual cues (可选的提示)

Part 1 可加一句中文概括:我们复现的是 SIGMOD 2025 的渐进式实体匹配论文,
核心问题是"在有限的比对预算下,怎样排序候选对才能更早找到真正匹配"。
如果担心英文流利度,可以整段用中文讲,报告本身是英文,评分要求未限定语言。

## Submission checklist

- [ ] Record the screencast (OBS/Zoom/Loom), 5-8 minutes, showing code and figures
- [ ] Upload to Google Drive/Dropbox/OneDrive, sharing = "Anyone with the link"
- [ ] Verify the link opens in an incognito window without login
- [ ] Put the link into `report/team_metadata.json` -> `"video_url"`
- [ ] Rebuild the report and confirm the link appears in Sec. 9
- [ ] Push the updated repository
