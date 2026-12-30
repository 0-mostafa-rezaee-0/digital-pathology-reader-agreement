"""Plans are checked by simulating the study they describe."""

import numpy as np
import pytest

from reader_agreement import categorical as cat
from reader_agreement import continuous as con
from reader_agreement import planner as plan


def test_proportion_plan_is_the_smallest_that_fits():
    n = plan.cases_for_proportion(0.9, 0.05)
    widths = [np.diff(cat.wilson(0.9 * m, m))[0] / 2 for m in (n, n - 1)]
    assert widths[0] <= 0.05 < widths[1]


def test_kappa_plan_gives_the_promised_width():
    rng = np.random.default_rng(1)
    n = plan.cases_for_kappa(0.6, 0.3, 0.1)
    p = plan.kappa_model(0.6, 0.3).ravel()
    found = [cat.cohen_kappa(rng.multinomial(n, p).reshape(2, 2)) for _ in range(400)]
    half = np.mean([(f["ci"][1] - f["ci"][0]) / 2 for f in found])
    assert half == pytest.approx(0.1, abs=0.01)


def test_rare_positives_need_far_more_cases():
    assert plan.cases_for_kappa(0.6, 0.03, 0.1) > 4 * plan.cases_for_kappa(0.6, 0.5, 0.1)
    with pytest.raises(ValueError):
        plan.kappa_model(-0.9, 0.1)


@pytest.mark.parametrize("rho, readers", [(0.6, 5), (0.8, 3), (0.9, 2)])
def test_icc_plan_gives_the_promised_width(rho, readers):
    rng = np.random.default_rng(2)
    n = plan.cases_for_icc(rho, readers, 0.1)
    half = []
    for _ in range(300):
        case = rng.normal(0, np.sqrt(rho), (n, 1))
        ci = con.icc(case + rng.normal(0, np.sqrt(1 - rho), (n, readers)))["ICC(1,1)"]["ci"]
        half.append((ci[1] - ci[0]) / 2)
    assert np.mean(half) == pytest.approx(0.1, abs=0.015)


def test_limits_plan_agrees_with_the_known_rule_of_thumb():
    # Bland: about 1.96 sqrt(3 / n) standard deviations, so 100 cases give 0.34.
    assert plan.cases_for_limits(0.34) == pytest.approx(100, abs=4)


def test_reader_plan_reaches_its_power():
    n = plan.cases_for_one_more_reader(sd_per_case=0.4, margin=0.05)
    rng = np.random.default_rng(3)
    draws = rng.normal(0, 0.4, (4000, n))
    low = draws.mean(1) - 1.96 * draws.std(1, ddof=1) / np.sqrt(n)
    assert (low > -0.05).mean() == pytest.approx(0.8, abs=0.03)


def test_more_cases_cannot_replace_readers():
    assert plan.cases_for_one_more_reader(0.4, 0.05, se_readers=0.03) is None
    assert plan.cases_for_one_more_reader(0.4, 0.05, true_index=-0.06) is None
    few = plan.cases_for_one_more_reader(0.4, 0.05, se_readers=0.0)
    assert plan.cases_for_one_more_reader(0.4, 0.05, se_readers=0.01) > few


def test_design_effect():
    assert plan.design_effect(1, 0.5) == 1
    assert plan.design_effect(10, 0.2) == pytest.approx(2.8)
