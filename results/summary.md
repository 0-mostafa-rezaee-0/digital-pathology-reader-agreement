# Results

Made by `scripts/make_report.py`. Brackets hold 95% intervals.

## 1. HER2 in stomach cancer: 460 cases, 15 pathologists (real)

| Measure, full scale 0 to 3+ | Value |
|---|---|
| Two readers give the same score | 59% (57% to 60%) |
| All 15 give the same score | 14% |
| Fleiss' kappa | 0.41 (0.38 to 0.44) |
| Gwet's AC1 | 0.46 (0.43 to 0.48) |
| Weighted kappa, mean of 105 pairs | 0.62 (0.59 to 0.66) |
| ICC(2,1) | 0.62 (0.58 to 0.66) |
| ICC(3,1) | 0.65 (0.62 to 0.68) |
| ICC(2,k) | 0.96 (0.95 to 0.97) |
| ICC(3,k) | 0.97 (0.96 to 0.97) |

| Question | Cases positive | Two readers agree | Kappa | AC1 | Agree on yes | Agree on no |
|---|---|---|---|---|---|---|
| 1+ or more | 80% | 82% | 0.43 | 0.73 | 89% | 54% |
| 2+ or more | 53% | 76% | 0.51 | 0.51 | 77% | 74% |
| 3+ or more | 12% | 93% | 0.67 | 0.91 | 71% | 96% |

**Two camps at 2+ or more.** 5 readers (6, 10, 13, 14, 15) call 27% to 40% of cases positive. The other 10 call 58% to 70% positive. Agreement inside the camps is 89% and 86%. Across them it is 63%. (The split is the largest gap in the shares, found after looking.)

![Two camps](fig_two_camps.png)

### Each pathologist in the algorithm's seat (margin 5 points)

- **exact:** 9 within margin, 6 not settled, 0 worse than margin. With the interval for these readers only, 9 of 15 would pass.
- **2+ or more:** 9 within margin, 6 not settled, 0 worse than margin. With the interval for these readers only, 9 of 15 would pass.
- **3+:** 14 within margin, 0 not settled, 1 worse than margin. With the interval for these readers only, 14 of 15 would pass.

![People take the test](fig_people_take_the_test.png)

| Pathologist | Index at 2+ or more | These readers only | Other readers too | Result | Weighted kappa with one other reader | Panels of three that give better than -5 |
|---|---|---|---|---|---|---|
| 1 | 4.6 | 3.4 to 5.7 | 0.9 to 8.2 | within margin | 0.32 to 0.86 | 97% |
| 2 | 1.8 | -0.0 to 3.5 | -3.2 to 6.8 | within margin | 0.40 to 0.79 | 88% |
| 3 | 6.3 | 5.5 to 7.0 | 3.0 to 9.5 | within margin | 0.38 to 0.91 | 97% |
| 4 | 2.9 | 1.3 to 4.4 | -0.7 to 6.5 | within margin | 0.41 to 0.78 | 96% |
| 5 | 2.7 | 1.2 to 4.0 | -2.4 to 7.8 | within margin | 0.36 to 0.80 | 92% |
| 6 | -10.7 | -13.0 to -8.5 | -23.6 to 2.2 | not settled | 0.30 to 0.75 | 45% |
| 7 | 4.9 | 3.8 to 6.0 | 1.9 to 8.0 | within margin | 0.37 to 0.91 | 97% |
| 8 | -6.6 | -9.5 to -3.7 | -9.9 to -3.3 | not settled | 0.30 to 0.46 | 49% |
| 9 | 2.8 | 1.1 to 4.3 | 0.1 to 5.5 | within margin | 0.40 to 0.79 | 94% |
| 10 | -6.5 | -8.4 to -4.7 | -20.7 to 7.7 | not settled | 0.35 to 0.86 | 67% |
| 11 | 5.1 | 4.1 to 6.0 | 0.8 to 9.3 | within margin | 0.37 to 0.87 | 97% |
| 12 | 4.7 | 3.5 to 5.7 | 1.0 to 8.3 | within margin | 0.36 to 0.87 | 97% |
| 13 | -4.6 | -6.2 to -3.1 | -18.3 to 9.1 | not settled | 0.38 to 0.87 | 66% |
| 14 | -3.6 | -5.1 to -2.0 | -16.5 to 9.3 | not settled | 0.38 to 0.84 | 67% |
| 15 | -3.7 | -5.1 to -2.2 | -17.2 to 9.8 | not settled | 0.36 to 0.87 | 67% |

### Planning a study like this one (margin 5 points, 80% power, true index 0)

100 random draws of a candidate and a panel from the 15 pathologists. The planner works out how many cases would be needed, given how much the panel's members differ.

| Readers on the panel | Draws in which some number of cases is enough | Median cases in those draws | Median smallest margin that endless cases could settle |
|---|---|---|---|
| 3 | 7% | 533 | 22 points |
| 5 | 6% | 300 | 13 points |
| 8 | 26% | 258 | 11 points |
| 11 | 28% | 307 | 8 points |
| 14 | 45% | 320 | 5 points |

## 2. Stromal lymphocytes in breast cancer (real, FDA pilot study)

Intervals draw whole slides and treat the readers as fixed.

| Group | Regions scored by all | Slides | ICC(2,1) | ICC(3,1) | ICC(2,k) |
|---|---|---|---|---|---|
| five readers | 471 of 564 | 64 | 0.60 (0.39 to 0.71) | 0.72 (0.55 to 0.80) | 0.88 (0.76 to 0.93) |
| six experts | 52 of 63 | 31 | 0.90 (0.79 to 0.95) | 0.91 (0.81 to 0.95) | 0.98 (0.96 to 0.99) |

**The case mix moves the ICC.** The gap limit is 1.96 x sqrt(2) x the standard deviation of one reading.

| Who and where | Regions scored by all | ICC(2,1) | Spread between regions (SD) | Mean gap between two readers | 95% gap limit | Gaps inside the limit |
|---|---|---|---|---|---|---|
| five readers, all their regions | 471 | 0.60 | 12 | 10 | 27 | 93% |
| five readers, the experts' regions | 31 | 0.63 | 24 | 18 | 51 | 95% |
| six experts, all their regions | 52 | 0.90 | 32 | 9 | 30 | 91% |
| five readers, regions scored by all eleven | 30 | 0.62 | 24 | 19 | 51 | 95% |
| six experts, regions scored by all eleven | 30 | 0.86 | 31 | 11 | 34 | 90% |

**Regions of one slide are alike.** ICC(3,1) of the five readers, 95% interval: 0.65 to 0.77 when regions are drawn, 0.55 to 0.80 when slides are drawn.

| Group | Question | Positive | Range over readers | Two readers agree | Kappa | AC1 |
|---|---|---|---|---|---|---|
| five readers | more than 10% | 29% | 12% to 75% | 68% (64% to 71%) | 0.22 (0.10 to 0.33) | 0.44 (0.37 to 0.52) |
| five readers | more than 40% | 6% | 4% to 12% | 94% (92% to 97%) | 0.54 (0.33 to 0.64) | 0.94 (0.90 to 0.97) |
| six experts | more than 10% | 47% | 39% to 55% | 92% (85% to 96%) | 0.83 (0.63 to 0.93) | 0.83 (0.71 to 0.93) |
| six experts | more than 40% | 31% | 18% to 38% | 88% (82% to 95%) | 0.72 (0.54 to 0.86) | 0.80 (0.65 to 0.94) |

| Pair of the five readers | Regions | Correlation | Concordance | Mean difference | Limits |
|---|---|---|---|---|---|
| pathologist3254 and pathologist5857 | 510 | 0.72 | 0.48 | 15.9 | -8 to 40 |
| pathologist3254 and resident4237 | 525 | 0.75 | 0.55 | 14.6 | -9 to 38 |
| pathologist3254 and unknown1105 | 513 | 0.63 | 0.50 | 11.9 | -16 to 40 |
| pathologist3254 and unknown6492 | 519 | 0.58 | 0.40 | 11.8 | -17 to 40 |
| pathologist5857 and resident4237 | 507 | 0.92 | 0.92 | -1.0 | -13 to 11 |
| pathologist5857 and unknown1105 | 493 | 0.77 | 0.74 | -4.0 | -23 to 15 |
| pathologist5857 and unknown6492 | 505 | 0.78 | 0.71 | -4.5 | -23 to 14 |
| resident4237 and unknown1105 | 513 | 0.79 | 0.77 | -3.0 | -23 to 17 |
| resident4237 and unknown6492 | 520 | 0.77 | 0.70 | -3.2 | -24 to 18 |
| unknown1105 and unknown6492 | 511 | 0.80 | 0.73 | -0.3 | -21 to 20 |

![Correlation is not agreement](fig_correlation_is_not_agreement.png)

## 3. Does the test keep its promise? (simulated)

An algorithm with a true index of -5 points should pass in about 2.5% of studies.

| Readers in the world | True index | Readers | Cases | Passed, these readers only | Passed, other readers too | Interval holds the truth, narrow | Interval holds the truth, wide |
|---|---|---|---|---|---|---|---|
| bell curve | -5 | 3 | 100 | 16.2% | 1.2% | 70.1% | 95.5% |
| bell curve | -5 | 3 | 400 | 32.5% | 2.1% | 42.9% | 92.5% |
| bell curve | -5 | 5 | 100 | 16.1% | 2.2% | 70.8% | 95.3% |
| bell curve | -5 | 5 | 400 | 29.6% | 2.9% | 45.7% | 93.3% |
| bell curve | -5 | 10 | 100 | 14.3% | 3.1% | 77.4% | 95.0% |
| bell curve | -5 | 10 | 400 | 24.8% | 3.4% | 53.6% | 93.9% |
| bell curve | -5 | 15 | 400 | 22.6% | 3.6% | 57.9% | 94.1% |
| bell curve | 0 | 3 | 100 | 38.6% | 3.9% | 77.7% | 98.2% |
| bell curve | 0 | 3 | 400 | 63.1% | 5.9% | 58.2% | 95.9% |
| bell curve | 0 | 5 | 100 | 48.1% | 12.3% | 80.0% | 96.9% |
| bell curve | 0 | 5 | 400 | 75.5% | 23.8% | 59.1% | 95.6% |
| bell curve | 0 | 10 | 100 | 60.6% | 33.0% | 83.6% | 96.6% |
| bell curve | 0 | 10 | 400 | 85.9% | 50.2% | 65.0% | 94.1% |
| bell curve | 0 | 15 | 400 | 91.0% | 64.4% | 70.0% | 94.2% |
| two camps | -5 | 3 | 100 | 25.8% | 0.3% | 59.6% | 96.2% |
| two camps | -5 | 3 | 400 | 44.3% | 0.0% | 28.4% | 95.6% |
| two camps | -5 | 5 | 100 | 16.8% | 0.4% | 68.2% | 98.8% |
| two camps | -5 | 5 | 400 | 40.5% | 0.0% | 35.0% | 99.0% |
| two camps | -5 | 10 | 100 | 10.0% | 3.7% | 78.1% | 96.2% |
| two camps | -5 | 10 | 400 | 22.1% | 7.1% | 59.4% | 92.8% |
| two camps | -5 | 15 | 400 | 18.5% | 7.8% | 64.7% | 92.2% |

Each row: 2001 simulated studies.

![False passes](fig_false_passes.png)

## 4. A real algorithm (cat intestine, real)

The slides are biopsies from **cats, not people**. 11 veterinary pathologists and a published model marked lymphocytes in one small region on each of 105 slides. The model was not built in this project.

**How many cells?** The numbers are mean gaps between two counts, in cells.

| Where | Model with a pathologist | Two pathologists | Index | These readers only | Other readers too | Margin | Result | Pathologists who pass |
|---|---|---|---|---|---|---|---|---|
| lamina propria | 5.3 | 5.3 | 0.00 | -0.46 to 0.44 | -1.04 to 1.04 | 0.93 | not settled | 5 of 11 |
| epithelium | 2.9 | 2.3 | -0.60 | -1.14 to -0.19 | -1.19 to -0.01 | 0.59 | not settled | 6 of 11 |

**The same cells?** F1: the share of marks that have a partner within the limit. Pairs of raters who both marked nothing are left out, which leaves 100 regions for the epithelium.

| Where | Model with a pathologist | Two pathologists | Index | These readers only | Other readers too | Margin | Result | Pathologists who pass |
|---|---|---|---|---|---|---|---|---|
| lamina propria, 3.5 micrometers | 64% | 65% | -0.9 | -3.0 to 0.9 | -4.0 to 2.1 | 5 | within margin | 9 of 11 |
| lamina propria, 5 micrometers | 65% | 65% | -0.5 | -2.3 to 1.1 | -3.3 to 2.3 | 5 | within margin | 8 of 11 |
| lamina propria, 7 micrometers | 67% | 67% | -0.3 | -2.1 to 1.2 | -3.1 to 2.5 | 5 | within margin | 8 of 11 |
| epithelium, 3.5 micrometers | 51% | 56% | -5.5 | -9.2 to -2.3 | -10.0 to -1.0 | 5 | not settled | 7 of 11 |
| epithelium, 5 micrometers | 51% | 57% | -5.5 | -9.1 to -2.2 | -9.9 to -1.0 | 5 | not settled | 7 of 11 |
| epithelium, 7 micrometers | 52% | 57% | -5.5 | -9.2 to -2.3 | -9.9 to -1.1 | 5 | not settled | 6 of 11 |
| either, 3.5 micrometers | 67% | 69% | -1.9 | -4.1 to 0.0 | -4.6 to 0.8 | 5 | within margin | 9 of 11 |
| either, 5 micrometers | 68% | 69% | -1.5 | -3.5 to 0.2 | -3.9 to 0.9 | 5 | within margin | 9 of 11 |
| either, 7 micrometers | 69% | 71% | -1.4 | -3.1 to 0.1 | -3.7 to 1.0 | 5 | within margin | 9 of 11 |

"Either" pools both places. Most cells are in the lamina propria, so those rows mostly repeat it. The next table asks about each place alone, at 3.5 micrometers, in three other ways.

| Variation: index of the model, in points | lamina propria | epithelium |
|---|---|---|
| As above | -0.9 (-4.0 to 2.1), within margin | -5.5 (-10.0 to -1.0), not settled |
| The partner may be labeled with the other place | -0.6 (-3.8 to 2.6), within margin | -5.3 (-10.4 to -0.2), not settled |
| Two raters who mark nothing count as agreement | -1.0 (-4.0 to 2.0), within margin | -7.1 (-12.0 to -2.1), not settled |
| Without the two pathologists who fit least | -2.5 (-5.1 to 0.1), not settled (without p04 and p07) | -7.0 (-11.3 to -2.7), not settled (without p06 and p11) |

**Against the majority.** Typical (median) F1 per region. A pathologist is compared with the majority of the other ten.

| Who | lamina propria | epithelium |
|---|---|---|
| Model, against all eleven | 70% | 67% |
| Model, against ten | 69% | 67% |
| Pathologists, mean | 75% | 75% |
| Pathologists, lowest and highest | 67% and 80% | 67% and 80% |

**Grade of the whole slide, moderate or marked?** Share of slides with the same answer. The model's density was cut into grades that are as common as the pathologists' grades. In the lamina propria the pathologists graded lymphocytes and plasma cells together; the model counts lymphocytes only.

| Where | Model with a pathologist | Two pathologists | Index | These readers only | Other readers too | Margin | Result | Pathologists who pass |
|---|---|---|---|---|---|---|---|---|
| lamina propria | 68% | 70% | -1.6 | -6.5 to 3.1 | -7.5 to 4.3 | 5 | not settled | 4 of 11 |
| epithelium | 64% | 72% | -8.0 | -14.3 to -2.5 | -16.7 to 0.6 | 5 | not settled | 4 of 11 |

![A real model](fig_real_model.png)

| Lymphocytes per region | lamina propria | epithelium |
|---|---|---|
| Mean over the 11 pathologists | 12.4 | 4.7 |
| Lowest and highest pathologist | 6.3 and 17.0 | 2.7 and 6.2 |
| Model | 14.9 | 6.2 |
| Model above the middle pathologist | 69% | 52% |
| Correlation, model with one pathologist | 0.78 to 0.87 | 0.70 to 0.83 |
| Correlation, model with the middle pathologist | 0.90 | 0.81 |
| ICC(2,1) of the pathologists | 0.68 (0.62 to 0.73) | 0.76 (0.70 to 0.81) |
| Grades: moderate or marked, over pathologists | 29% to 80% | 21% to 80% |
| Grades: linear kappa between two pathologists | 0.11 to 0.64 | 0.17 to 0.61 |
| Grades: slides on which all 11 agree | 1 | 3 |

**Does the interval hold for counts?** (simulated)

| True index | Readers | Cases | Passed, these readers only | Passed, other readers too | Interval holds the truth, wide |
|---|---|---|---|---|---|
| -1 cells | 11 | 105 | 21.0% | 3.0% | 94.2% |
| 0 cells | 11 | 105 | 71.5% | 35.8% | 94.1% |

2000 simulated studies per row, margin 1 cell. A true index of -1 should pass in about 2.5% of studies. The interval was not simulated for F1.
