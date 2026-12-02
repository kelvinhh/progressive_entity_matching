# Video recording guide

The course introduction (page 7) specifies an **8–10 minute** screencast on the paper, our implementation, and the experimental results. Use the [five-presenter script](../presentation/script.md) and [PowerPoint deck](../presentation/DSC5003-presentation.pptx). The same script is embedded in the slide notes and targets **9:00**, including handovers.

## Recording plan

| Time | Presenter | What to show |
| --- | --- | --- |
| 0:00–2:00 | Pan Haonian | Paper, comparison budget, four stages, and candidate generation |
| 2:00–3:35 | WANG Yashi | Scheduler rules and correctness checks |
| 3:35–5:10 | LIN Zhijian | Datasets, pinned reference code, and audit |
| 5:10–6:40 | Tao Shen | Baseline results and the 42-setting sweep |
| 6:40–9:00 | Yihui Li | Runtime, Abt–Buy Table 5 replay, and conclusions |

Keep the results visible as they are explained. On slide 14, distinguish the authors' bilateral workflow from the comparison on shared Abt neighborhoods. Use the recorded AUC values on the slide and the [experiment notes](../results/abt_buy_table5/README.md) if anyone asks about the metric or historical environment.

For the implementation section, prepare the [scheduler source](../src/pem/scheduling.py) and the existing test command if you want to show code or a verification run alongside the slides. Time the complete recording, including screen changes, before exporting.

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## After recording

- Upload the video and test the sharing link in a signed-out window.
- Set `video_url` in [team_metadata.json](../report/team_metadata.json).
- [Rebuild the report](../report/README.md) and check that the video link appears in section 9.
