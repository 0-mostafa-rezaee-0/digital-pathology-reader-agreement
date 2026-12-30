# Scripts

Run from the project folder, in this order. Each takes a minute or less.

| Script | What it does |
|---|---|
| prepare_data.py | Makes the example tables from the original downloads (only needed once) |
| prepare_cat_data.py | Makes the tables of the cat study from three original files (only needed once; needs rdata) |
| analyze_real_data.py | Writes results/her2_gastric.json and results/tils.json |
| analyze_algorithm.py | The test on a real model. Writes results/cat_lymphocytes.json |
| check_interval.py | Simulates studies to test the intervals. Writes results/interval_check.json |
| check_count_interval.py | The same for counts. Writes results/count_interval_check.json |
| make_report.py | Writes results/summary.md and the figures |
