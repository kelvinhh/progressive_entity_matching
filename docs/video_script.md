# Video recording guide

Target a **5–8 minute** screencast explaining the selected paper, our implementation approach, and the experimental results. Use the [five-presenter script](../presentation/script.md) and 14-slide [PowerPoint deck](../presentation/DSC5003-presentation.pptx). The same script is embedded in the slide notes and targets **7:00** (`1:25` each for the first four presenters and `1:20` for the closing segment — all within `1:25`), including handovers.

## Recording plan

| Time | Presenter | What to show |
| --- | --- | --- |
| 0:00–1:25 | PAN Haonian | Paper, comparison budget, four stages, and candidate generation (Slides 1–5) |
| 1:25–2:50 | WANG Yashi | Scheduler rules and three-layer correctness verification (Slides 6–7) |
| 2:50–4:15 | LIN Zhijian | Datasets, pinned reference audit, and fixed-baseline results (Slides 8–10) |
| 4:15–5:40 | LI Yihui | 42-setting sensitivity sweep and three-dataset Table 5 replay (Slides 11–12) |
| 5:40–7:00 | SHEN Tao | Runtime/memory profiling and conclusions (Slides 13–14) |

Keep the results visible as they are explained. On slide 12, distinguish the published workflow replay from the comparison on shared candidates. The [experiment notes](../results/table5_comparison/README.md) describe the metric and data limitations.

For the implementation section, prepare the [scheduler source](../src/pem/scheduling.py) and the existing test command if you want to show code or a verification run alongside the slides. Time the complete recording, including screen changes, before exporting.

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## After recording

- Upload the video and test the sharing link in a signed-out window.
- Set `video_url` in [team_metadata.json](../report/team_metadata.json).
- [Rebuild the report](../report/README.md) and check that the video link appears in section 9.
