"""Worked examples with known answers, from the papers that introduced the methods."""

import numpy as np
import pytest

from reader_agreement import categorical as cat
from reader_agreement import continuous as con

# Shrout and Fleiss (1979): six subjects, four judges.
JUDGES = [[9, 2, 5, 8], [6, 1, 3, 2], [8, 4, 6, 8], [7, 1, 2, 6], [10, 5, 6, 9], [6, 2, 4, 7]]

# Bland and Altman (1986): peak flow, large and mini meter, 17 people, first readings.
LARGE = [494, 395, 516, 434, 476, 557, 413, 442, 650, 433, 417, 656, 267, 478, 178, 423, 427]
MINI = [512, 430, 520, 428, 500, 600, 364, 380, 658, 445, 432, 626, 260, 477, 259, 350, 451]


def test_six_icc_forms_of_shrout_and_fleiss():
    found = con.icc(JUDGES)
    published = [0.17, 0.29, 0.71, 0.44, 0.62, 0.91]
    assert [round(found[f]["value"], 2) for f in con.ICC_FORMS] == published


def test_peak_flow_limits_of_bland_and_altman():
    found = con.bland_altman(LARGE, MINI)
    assert found["bias"] == pytest.approx(-2.1, abs=0.05)
    assert found["sd"] == pytest.approx(38.8, abs=0.05)
    # The paper multiplies by 2, this code by 1.96.
    assert found["bias"] - 2 * found["sd"] == pytest.approx(-79.7, abs=0.1)
    assert found["bias"] + 2 * found["sd"] == pytest.approx(75.5, abs=0.1)
    assert found["bias_ci"] == pytest.approx([-22.0, 17.8], abs=0.1)
    # The 1986 paper uses the simpler sqrt(3 s2 / n) and prints -114.3 to -45.1.
    assert found["lower_ci"] == pytest.approx([-114.3, -45.1], abs=2.5)


def test_peak_flow_correlation_is_high_all_the_same():
    sums = con.two_way_sums(LARGE, MINI).sum(0)
    assert con.pearson(sums) == pytest.approx(0.94, abs=0.005)


@pytest.mark.parametrize(
    "cells, agreement, kappa, ac1, positive, negative",
    [
        ((40, 9, 6, 45), 0.85, 0.70, 0.70, 0.84, 0.86),
        ((80, 10, 5, 5), 0.85, 0.32, 0.81, 0.91, 0.40),
        ((45, 15, 25, 15), 0.60, 0.13, 0.27, 0.69, 0.43),
        ((25, 35, 5, 35), 0.60, 0.26, 0.21, 0.56, 0.64),
    ],
)
def test_the_kappa_paradox_tables(cells, agreement, kappa, ac1, positive, negative):
    """Same agreement, very different kappa. Counts as in Shankar and Bangdiwala (2014)."""
    both, first, second, neither = cells
    found = cat.cohen_kappa([[neither, second], [first, both]])
    assert found["observed"] == pytest.approx(agreement)
    assert found["kappa"] == pytest.approx(kappa, abs=0.005)
    pairs = [[1, 1]] * both + [[1, 0]] * first + [[0, 1]] * second + [[0, 0]] * neither
    ratings = np.array(pairs, float)
    sums = cat.multi_reader_sums(cat.counts_per_case(ratings, [0, 1])).sum(0)
    assert cat.gwet_ac1(sums) == pytest.approx(ac1, abs=0.006)
    specific = cat.specific_sums(ratings).sum(0)
    assert cat.positive_agreement(specific) == pytest.approx(positive, abs=0.006)
    assert cat.negative_agreement(specific) == pytest.approx(negative, abs=0.006)


def test_her2_table_matches_its_paper():
    """Zhu and others (iScience 2026) print these for the same 460 cases and 15 pathologists."""
    from conftest import EXAMPLES

    from reader_agreement import read_csv

    table = read_csv(EXAMPLES / "her2_gastric.csv")
    assert table.ratings.shape == (460, 15) and not np.isnan(table.ratings).any()

    def fleiss(ratings, values):
        return cat.fleiss_kappa(cat.multi_reader_sums(cat.counts_per_case(ratings, values)).sum(0))

    def unanimous(ratings):
        return (ratings == ratings[:, :1]).all(1).mean()

    r = table.ratings
    assert fleiss(r, [0, 1, 2, 3]) == pytest.approx(0.41, abs=0.005)
    assert unanimous(r) == pytest.approx(0.14, abs=0.005)
    assert fleiss(r >= 3, [0, 1]) == pytest.approx(0.67, abs=0.005)
    assert unanimous(r >= 3) == pytest.approx(0.74, abs=0.005)
    assert fleiss(r >= 2, [0, 1]) == pytest.approx(0.51, abs=0.005)
    assert fleiss(r >= 1, [0, 1]) == pytest.approx(0.43, abs=0.005)
    assert unanimous(r >= 1) == pytest.approx(0.53, abs=0.005)
