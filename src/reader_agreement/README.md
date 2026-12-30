# The package

| File | Content |
|---|---|
| table.py | Reads a CSV, recognizes the columns, puts categories in order |
| categorical.py | Percent agreement, kappas, AC1, positive and negative agreement |
| continuous.py | Six ICC forms, Bland-Altman limits, concordance, gap between readers |
| resample.py | Bootstrap over whole cases or slides |
| one_more_reader.py | The index, its two intervals, and every reader in the seat |
| marks.py | Do two raters mark the same objects? One-to-one matching and F1 (Python only) |
| planner.py | Sample sizes |
| report.py | `analyze()`: everything in one call |
| simulate.py | Invented readers with known habits |
| rng.py | Random numbers that match the browser's |
| cli.py | The command `reader-agreement` |

`web/stats.mjs` and `web/table.mjs` repeat this code for the browser. Change both, then run
`tests/test_web.py`.
