# Table 5 Join replay across three datasets

We replay the authors' published Join configurations for EC, BFS, DFS, and Hybrid on Restaurants (D1), Abt–Buy (D2), and DBLP–ACM (D4). The [artifact and reference results][artifact] supply the data, settings, and published AUC. We pin the [pyJedAI implementation][pyjedai] separately.

## What the comparison measures

- **Workflow replay:** Use each scheduler's published candidate settings and the artifact's default selection of all fields. Compare all ten budgets using the pyJedAI AUC convention. For D4, read the percent-delimited CSV with literal double quotes because the author's default Python parser errors. This retains all 2,616 and 2,294 records and 2,224 labeled pairs.
- **Scheduler alignment:** On each BFS/Hybrid candidate graph, give the pinned reference and course schedulers the same weights and neighborhoods on the left side. Compare pair order and the sequence of true matches. This controls the input separately from the author's bilateral indexing.

`metrics.csv` contains the 120 newly consolidated replay rows. `summary.csv` contains the maximum absolute AUC gap in percentage points for each scheduler and the count of budgets with the same leading strategy set. AUC ties use a tolerance of 1e-12. `alignment.csv` records the shared-neighborhood order checks and `manifest.json` records the files, settings, and hashes. The author's original results remain at [the source][artifact].

The comparison covers three linkage datasets and four Join configurations. The exact Cora labels and historical dependency versions remain unverified. The closest pinned Cora mirror contains 1,879 records and 62,891 labeled pairs, compared with 1,878 and 62,892 in the paper. The run does not establish comparable performance across machines.

## Relationship to the fixed baseline

This directory replays the authors' published Join settings, which differ from the fixed baseline in `results/first_real_data_baseline.md` (3-gram cosine, right-side indexing, k=10). The contrast is largest on Restaurants: at `B = 89`, EC reaches `0.7416` recall here and `0.0112` in the fixed baseline. The baseline failure is therefore a property of that front-end; see the [ranking diagnostics](../ranking_diagnostics.md), where the budget-sized prefix is filled with near-identical non-matches. Neither run isolates the effect of an individual setting.

`results/abt_buy_table5/` is the earlier single-dataset study that this directory extends. It contains the controlled shared-neighborhood variants for Abt–Buy; its bilateral Abt–Buy replay rows are identical to the D2 rows here.

## Reproduce

Use Python 3.12, the dependency versions listed in the [original replay instructions](../abt_buy_table5/README.md), and an authenticated GitHub CLI. From the repository root:

```sh
.venv/bin/python results/abt_buy_table5/fetch_inputs.py outputs/table5-inputs
for dataset in D1 D2 D4; do
  for workflow in bfs-hybrid ec dfs; do
    .venv/bin/python results/abt_buy_table5/run.py --inputs outputs/table5-inputs \
      --project . --benchmark "$dataset" --workflow "$workflow" \
      --output "outputs/table5-runs/$dataset/$workflow"
  done
done
.venv/bin/python results/table5_comparison/summarize.py --runs outputs/table5-runs \
  --published outputs/table5-inputs/author/results/PER.csv --output outputs/table5-summary
```

[artifact]: https://github.com/JacobMaciejewski/PER-Design-Space-Exploration/tree/09eeb4a27dacf41eb6db11d9ae898b4ac3e17bbd
[pyjedai]: https://github.com/AI-team-UoA/pyJedAI/tree/eb446095f921af3207bbefd570cc65e818194419
