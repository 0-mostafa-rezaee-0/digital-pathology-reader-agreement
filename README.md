# Reader agreement

**Live demo:** https://digital-pathology-reader-agreement.vercel.app

Is a digital pathology score as good as one more reader? This tool takes a table of ratings (cases by
readers, plus an algorithm if there is one) and answers with the right agreement statistics, their
intervals, and a test.

> **Research and teaching demo.** Not a medical device, not a diagnosis.

- **Learn:** [docs/lesson.md](docs/lesson.md), a plain-English lesson that stands alone
- **Play:** the page in [web](web/README.md). Paste your own table; it stays in your browser
- **Check:** [results/summary.md](results/summary.md) for all numbers,
  [docs/sources.md](docs/sources.md) for the evidence

## What real readers showed

Data: 15 pathologists who scored the same 460 stomach cancers for HER2
([Zenodo](https://doi.org/10.5281/zenodo.18357643)), and an [FDA pilot study](https://github.com/DIDSR/HTT)
of immune cells in breast cancer. One more set, from cats, holds a real algorithm; see below.

1. **There was no single "pathologist" to agree with.** Ten readers scored 58% to 70% of the same tumors
   2+ or higher and five scored 27% to 40% so. Agreement on that question was 89% and 86% inside the
   two groups and 63% across them.
2. **Six of 15 real pathologists do not pass the test we would give an algorithm** (margin 5 points). All
   five from the smaller group are among them. The test rewards the majority, not the truth.
3. **One reference reader can make anything look good or bad.** The same person had a weighted kappa of 0.35
   with one colleague and 0.86 with another.
4. **The same ICC can hide twice the disagreement.** Five readers of immune cells had an ICC of 0.60 on all
   their regions and 0.63 on a more varied part of them, while the usual gap between two of them (95% limit)
   went from 27 to 51 points.
5. **More cases do not replace readers.** In simulation, an interval that ignores the choice of readers
   wrongly passed 16% of algorithms with 3 readers and 100 cases, and 32% with 400 cases. The target is 2.5%.
   The interval used here passed 1% to 4%, but 7% to 8% when 10 or 15 readers fell into two camps, as they do
   in the HER2 table.

![Fifteen real pathologists take the test](results/fig_people_take_the_test.png)

## A real algorithm takes the test (cat slides)

A published model and 11 veterinary pathologists marked lymphocytes in one region on each of 105 slides
of **cat** intestine ([BioImage Archive S-BIAD1129](https://doi.org/10.6019/S-BIAD1129)). It is an exercise in
method. It says nothing about software for people.

| Question | Two pathologists | Model with a pathologist | Index and interval | Result |
|---|---|---|---|---|
| Same cells, lamina propria (F1) | 65% | 64% | -0.9 (-4.0 to 2.1), margin 5 | passes |
| Same cells, epithelium (F1) | 56% | 51% | -5.5 (-10.0 to -1.0), margin 5 | not settled |
| Cell count, lamina propria (mean gap) | 5.3 | 5.3 | 0.00 (-1.04 to 1.04), margin 0.93 | not settled |
| Cell count, epithelium (mean gap) | 2.3 | 2.9 | -0.60 (-1.19 to -0.01), margin 0.59 | not settled |

The pass is narrow. It means that the model matches a pathologist about as often as two pathologists match each
other, not that its marks are right. Without the two pathologists who fit the others least, it becomes "not
settled". In the epithelium the model does worse than an average pathologist. Against the majority of the panel,
it is behind most pathologists in both layers. Grades of whole slides settled nothing. The interval has not been
simulated for F1.

![A real model beside 11 pathologists](results/fig_real_model.png)

## What it computes

| Scores | Statistics |
|---|---|
| Categories | percent agreement, Cohen's, weighted and Fleiss' kappa, Gwet's AC1, share of cases where all agree |
| A clinical cut-off | the same, plus positive and negative agreement |
| Numbers | six ICC forms, Bland-Altman limits, concordance, correlation, gap between two readers |
| One more reader | index of interchangeability with two intervals, and every human in the algorithm's seat |
| Marks on an image (Python only) | F1 between two raters, and the one-more-reader test on it |
| Planning | cases needed for agreement, kappa, ICC, limits, and the one-more-reader test |

Intervals can keep regions of one slide together. Missing scores are allowed.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                              # about ten seconds; see tests/README.md for the page test
python -m http.server -d web 8000   # the page, at http://localhost:8000
reader-agreement web/examples/her2_gastric.csv --algorithm "Pathologist 10" --cutoff 2
```

In Python:

```python
from reader_agreement import analyze, read_csv

table = read_csv("web/examples/her2_gastric.csv", algorithm="Pathologist 10")
result = analyze(table, cutoff=2)["one_more_reader"]
print(round(result["index"], 3), result["verdict"])   # -0.065 not settled
```

## How it was checked

- Against printed examples: Shrout and Fleiss (1979), Bland and Altman (1986), the kappa paradox tables, and
  the paper behind the HER2 table
- Against `statsmodels` and `pingouin` on random tables
- The browser code against the Python code: every number equal to eight digits, on real and messy tables
- The cat study: the typical F1 against the majority opinion and the range of kappa come out as the authors
  printed them. All counts were compared with the authors' own table once, by hand
- The intervals and the planner by simulation

## Folders

| Folder | Content |
|---|---|
| [docs](docs/README.md) | The lesson and the sources |
| [src](src/README.md) | The Python package |
| [tests](tests/README.md) | Tests against known answers |
| [scripts](scripts/README.md) | Data preparation, analysis and report |
| [results](results/README.md) | Numbers and figures |
| [data](data/README.md) | Marks and grades of the cat study |
| [web](web/README.md) | The demo page and the example tables |

See [STATUS.md](STATUS.md) for what is done and what is not, [DEPLOY.md](DEPLOY.md) for Vercel, and
[DATA_LICENSES.md](DATA_LICENSES.md) for the data.

## Part of a series

One of eight research demos on digital scores in cancer pathology. All of them are on [one page](https://digital-pathology-score.vercel.app).
