"""The same numbers as established packages, on random tables."""

import numpy as np
import pytest

from reader_agreement import categorical as cat
from reader_agreement import continuous as con


@pytest.fixture
def ratings():
    rng = np.random.default_rng(5)
    truth = rng.normal(size=(80, 1))
    return np.clip(np.round(truth + rng.normal(0, 0.6, (80, 5)) + 1.5), 0, 3)


@pytest.mark.parametrize("ours, theirs", [("none", None), ("linear", "linear"),
                                          ("quadratic", "quadratic")])
def test_cohen_kappa_and_its_interval(ratings, ours, theirs):
    from statsmodels.stats.inter_rater import cohens_kappa

    table = cat.cross_table(ratings[:, 0], ratings[:, 1], [0, 1, 2, 3])
    found, expected = cat.cohen_kappa(table, ours), cohens_kappa(table, wt=theirs)
    assert found["kappa"] == pytest.approx(expected.kappa)
    assert found["ci"] == pytest.approx([expected.kappa_low, expected.kappa_upp])


def test_fleiss_kappa(ratings):
    from statsmodels.stats.inter_rater import fleiss_kappa

    counts = cat.counts_per_case(ratings, [0, 1, 2, 3])
    ours = cat.fleiss_kappa(cat.multi_reader_sums(counts).sum(0))
    assert ours == pytest.approx(fleiss_kappa(counts))


def test_wilson_interval():
    from statsmodels.stats.proportion import proportion_confint

    for x, n in [(0, 10), (7, 9), (430, 460)]:
        assert cat.wilson(x, n) == pytest.approx(proportion_confint(x, n, method="wilson"))


def test_icc_and_intervals(ratings):
    import pandas as pd
    import pingouin

    noisy = ratings + np.random.default_rng(1).normal(0, 0.2, ratings.shape)
    frame = pd.DataFrame(noisy).melt(ignore_index=False).reset_index()
    frame.columns = ["case", "reader", "score"]
    theirs = pingouin.intraclass_corr(frame, targets="case", raters="reader", ratings="score")
    ci_name = next(c for c in theirs.columns if c.startswith("CI"))
    ours = con.icc(noisy)
    for form, (_, row) in zip(con.ICC_FORMS, theirs.iterrows(), strict=True):
        assert ours[form]["value"] == pytest.approx(row["ICC"], abs=1e-6), form
        assert ours[form]["ci"] == pytest.approx(list(row[ci_name]), abs=0.006), form


def test_concordance_drops_when_a_reader_shifts():
    x = np.arange(50.0)
    same = con.concordance(con.two_way_sums(x, x).sum(0))
    moved = con.concordance(con.two_way_sums(x, x + 10).sum(0))
    assert same == pytest.approx(1)
    assert moved == pytest.approx(2 * x.var() / (2 * x.var() + 100))
    assert con.pearson(con.two_way_sums(x, x + 10).sum(0)) == pytest.approx(1)


def test_icc_interval_keeps_slides_together():
    from reader_agreement import Table, analyze

    rng = np.random.default_rng(3)
    slide = rng.normal(0, 10, (15, 1))
    scores = np.repeat(slide, 8, axis=0) + rng.normal(0, 4, (120, 4))
    widths = []
    for clusters in (np.arange(120), np.repeat(np.arange(15), 8)):
        numbers = analyze(Table(scores, list("abcd"), clusters=clusters))["numbers"]
        low, high = numbers["icc"]["ICC(3,1)"]["ci_resampled"]
        widths.append(high - low)
    assert widths[1] > 1.7 * widths[0]


def test_unanimity_curve_by_drawing_readers(ratings):
    from itertools import combinations

    curve = cat.unanimity_curve(cat.counts_per_case(ratings, [0, 1, 2, 3]))
    for m in (2, 3, 5):
        drawn = [(ratings[:, c] == ratings[:, [c[0]]]).all(1).mean() for c in map(list, combinations(range(5), m))]
        assert curve[m - 2] == pytest.approx(np.mean(drawn))


def test_reader_gap_covers_about_95_percent_of_pairs():
    rng = np.random.default_rng(2)
    scores = rng.normal(0, 20, (4000, 1)) + rng.normal(0, 5, (1, 40)) + rng.normal(0, 8, (4000, 40))
    gap = con.reader_gap(con.anova_sums(scores).sum(0))
    first, second = scores[:, :20], scores[:, 20:]
    assert (np.abs(first - second) < gap).mean() == pytest.approx(0.95, abs=0.02)
