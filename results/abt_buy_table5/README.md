# Abt–Buy Table 5 comparison

This follow-up replays the published Abt–Buy (D2) BFS and Hybrid Join configurations and then compares our schedulers with pyJedAI on identical weighted candidates. The historical software environment is unknown.

## Method

- Use the [paper artifact at 09eeb4a](https://github.com/JacobMaciejewski/PER-Design-Space-Exploration/tree/09eeb4a27dacf41eb6db11d9ae898b4ac3e17bbd) for the datasets, configurations, and published results, and [pyJedAI at eb44609](https://github.com/AI-team-UoA/pyJedAI/tree/eb446095f921af3207bbefd570cc65e818194419) for vectorization, candidate selection, and reference scheduling. Run the relevant original components in isolation. Check input file hashes before use.
- Use the artifact's default field selection, including `id` and `aggregate value`, for character 5-gram TF-IDF with squared Euclidean similarity, bilateral indexing, and five neighbors per query. Both datasets contain 1,076 records. The 1,076 labeled matches are used for evaluation.
- Preserve both directional neighborhoods in the reference replay. For the controlled comparison, deduplicate the union, take the larger weight for any repeated pair, and group by Abt record for both implementations. Both methods then receive exactly the same edges and weights.
- Evaluate budgets from 1,076 to 10,760 in steps of 1,076. Compare the published AUC to the pyJedAI convention, which uses actual emissions. The CSV also includes the fixed-budget PR used elsewhere in this repository.

## Results

The bilateral union contains 7,371 candidate pairs and covers 1,053 of the 1,076 true matches (97.86%). At the smallest budget:

| Scheduler | Published AUC | Reference replay, bilateral | Reference scheduler, shared Abt neighborhoods | Our scheduler, shared Abt neighborhoods |
| --- | ---: | ---: | ---: | ---: |
| BFS | 0.39708 | 0.39738 | 0.38487 | 0.38487 |
| Hybrid | 0.39723 | 0.39738 | 0.38487 | 0.41311 |

- Across the ten budgets, the maximum absolute AUC deviation from the published results is 0.00225 for BFS and 0.00342 for Hybrid. BFS leads in nine budgets in the bilateral replay and ties at the smallest budget.
- On shared Abt neighborhoods, both BFS implementations emit the same pair at all 7,371 positions. Changing the reference from bilateral to Abt-only neighborhoods changes the order from the first pair.
- On those same neighborhoods, Hybrid differs from the first pair. The pinned HB implementation visits nodes in descending mean weight during the first pass. Our Hybrid globally sorts the best edge from each neighborhood, following the description in [paper §6](https://doi.org/10.1145/3709715). At the first budget both reach the same recall, with an AUC difference of 0.02824.
- The historical runtime and exact candidate output are still unverified. This replay does not isolate the effect of swapping data mirrors or removing individual fields.

## Reproduce

With Python 3.12 and an authenticated GitHub CLI, run these commands from the repository root:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install numpy==2.4.6 pandas==2.2.3 scipy==1.15.2 scikit-learn==1.6.1 networkx==3.4.2 tqdm==4.67.1
.venv/bin/python results/abt_buy_table5/fetch_inputs.py outputs/abt_buy_table5_inputs
.venv/bin/python results/abt_buy_table5/run.py --inputs outputs/abt_buy_table5_inputs --project . --output outputs/abt_buy_table5
```

See [metrics.csv](metrics.csv) for all 60 measured rows, [order_comparison.csv](order_comparison.csv) for order agreement, and [manifest.json](manifest.json) for the input hashes and environment. The published CSV and raw datasets are fetched into the ignored outputs directory.
