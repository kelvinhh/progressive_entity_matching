# Ranking diagnostics

Descriptive measurements produced by `scripts/diagnose_ranking.py` on the
prepared benchmarks. They explain the failure modes of the fixed baseline;
no configuration is selected from them.

## cora_large_variant

- Records: 1879 left / None right
- Candidates: 13079; ground-truth pairs: 62891
- Retained true pairs: 10122 (candidate recall 0.1609; missing 52769)
- Score rank AUC (true vs false candidate): 0.9059
  - true-pair scores: median 0.862, p90 1.0, max 1.0
  - false-pair scores: median 0.3367, p90 0.821, max 1.0
- Within-neighbourhood rank of the true match: median 1.0, mean 1.05, rank 1 in 98.1% of queries
- Node score aggregates: queries with a true match have median mean score 0.8117 and median best score 1.0; queries without one have 0.2633 and 0.3238
- Score-ordered prefix of |GT| = 62891 comparisons contains 10122 of 10122 retained true pairs; cutoff score 0.0718, reached by 13079 candidates; 16.7% of the prefix scores above 0.999999; 85.8% of its candidates involve a record whose text is not unique (base rate 85.8%)
- Left text: 1051/1879 distinct, 64.0% share their text with another record, mean 17.79 words, largest repeat 23

| Budget | Share of candidates | EC | BFS | DFS | Hybrid |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 131 | 1% | 0.0021 | 0.0021 | 0.0021 | 0.0021 |
| 654 | 5% | 0.0103 | 0.0103 | 0.0099 | 0.0103 |
| 1308 | 10% | 0.0207 | 0.0201 | 0.0199 | 0.0203 |
| 3270 | 25% | 0.0512 | 0.0475 | 0.0490 | 0.0486 |
| 6540 | 50% | 0.0989 | 0.0894 | 0.0952 | 0.0960 |
| 13079 | 100% | 0.1609 | 0.1609 | 0.1609 | 0.1609 |
| 62891 | 481% | 0.1609 | 0.1609 | 0.1609 | 0.1609 |

## d1_restaurants

- Records: 339 left / 2256 right
- Candidates: 3390; ground-truth pairs: 89
- Retained true pairs: 89 (candidate recall 1.0000; missing 0)
- Score rank AUC (true vs false candidate): 0.9493
  - true-pair scores: median 0.8687, p90 0.9119, max 0.9367
  - false-pair scores: median 0.2654, p90 0.6587, max 1.0
- Within-neighbourhood rank of the true match: median 1, mean 1.0, rank 1 in 100.0% of queries
- Node score aggregates: queries with a true match have median mean score 0.2552 and median best score 0.8687; queries without one have 0.3284 and 0.7479
- Score-ordered prefix of |GT| = 89 comparisons contains 1 of 89 retained true pairs; cutoff score 0.9274, reached by 89 candidates; 87.6% of the prefix scores above 0.999999; 14.6% of its candidates involve a record whose text is not unique (base rate 37.9%)
- Left text: 238/339 distinct, 31.9% share their text with another record, mean 3.07 words, largest repeat 43
- Right text: 1565/2256 distinct, 33.8% share their text with another record, mean 2.9 words, largest repeat 119

| Budget | Share of candidates | EC | BFS | DFS | Hybrid |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 34 | 1% | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| 89 | 3% | 0.0112 | 0.0112 | 0.0000 | 0.0899 |
| 170 | 5% | 0.6180 | 0.2360 | 0.0000 | 0.6966 |
| 339 | 10% | 0.8539 | 1.0000 | 0.0000 | 1.0000 |
| 848 | 25% | 1.0000 | 1.0000 | 0.0112 | 1.0000 |
| 1695 | 50% | 1.0000 | 1.0000 | 0.2360 | 1.0000 |
| 3390 | 100% | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

## d2_abt_buy

- Records: 1076 left / 1076 right
- Candidates: 10760; ground-truth pairs: 1076
- Retained true pairs: 1062 (candidate recall 0.9870; missing 14)
- Score rank AUC (true vs false candidate): 0.9304
  - true-pair scores: median 0.4835, p90 0.6472, max 0.894
  - false-pair scores: median 0.2365, p90 0.3877, max 0.7299
- Within-neighbourhood rank of the true match: median 1.0, mean 1.31, rank 1 in 85.9% of queries
- Node score aggregates: queries with a true match have median mean score 0.2724 and median best score 0.491; queries without one have 0.2596 and 0.4037
- Score-ordered prefix of |GT| = 1076 comparisons contains 687 of 1062 retained true pairs; cutoff score 0.4477, reached by 1076 candidates; 0.0% of the prefix scores above 0.999999; 1.9% of its candidates involve a record whose text is not unique (base rate 1.4%)
- Left text: 1076/1076 distinct, 0.0% share their text with another record, mean 45.61 words, largest repeat 1
- Right text: 1064/1076 distinct, 1.6% share their text with another record, mean 15.11 words, largest repeat 5

| Budget | Share of candidates | EC | BFS | DFS | Hybrid |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 108 | 1% | 0.0939 | 0.0883 | 0.0093 | 0.0985 |
| 538 | 5% | 0.3987 | 0.4108 | 0.0493 | 0.4665 |
| 1076 | 10% | 0.6385 | 0.8476 | 0.0994 | 0.8476 |
| 2690 | 25% | 0.8717 | 0.9349 | 0.2463 | 0.8773 |
| 5380 | 50% | 0.9665 | 0.9730 | 0.4935 | 0.9247 |
| 10760 | 100% | 0.9870 | 0.9870 | 0.9870 | 0.9870 |

