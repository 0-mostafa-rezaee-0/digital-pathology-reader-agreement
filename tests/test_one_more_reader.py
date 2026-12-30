import numpy as np
import pytest
from scipy.stats import norm
from scipy.stats import t as t_dist

from reader_agreement import every_reader_as_candidate, one_more_reader
from reader_agreement import simulate as sim
from reader_agreement.one_more_reader import planning_values, verdict
from reader_agreement.resample import Resampler


def test_index_by_hand():
    # Case 1: the algorithm agrees with 2 of 3 readers; 1 of 3 reader pairs agree.
    # Case 2: the algorithm agrees with nobody; all reader pairs agree.
    ratings = [[1, 1, 2], [0, 0, 0]]
    found = one_more_reader(ratings, [1, 3])
    assert found["algorithm_reader"] == pytest.approx((2 / 3 + 0) / 2)
    assert found["reader_reader"] == pytest.approx((1 / 3 + 1) / 2)
    assert found["index"] == pytest.approx(-1 / 3)


def slow_index(ratings, algorithm):
    """The definition, with plain loops, as a check on the fast code."""
    first, second = [], []
    for row, a in zip(ratings, algorithm, strict=True):
        k = len(row)
        first.append(np.mean([x == a for x in row]))
        second.append(np.mean([row[i] == row[j] for i in range(k) for j in range(i + 1, k)]))
    return np.mean(first) - np.mean(second)


def test_both_intervals_against_plain_loops():
    rng = np.random.default_rng(21)
    ratings, score = rng.integers(0, 3, (60, 4)), rng.integers(0, 3, 60)
    ratings[:, 1:3] = ratings[:, :1]  # some agreement, so that the readers matter
    found = one_more_reader(ratings, score, reps=1500, seed=5)
    again = []
    for _ in range(1500):
        i = rng.integers(0, 60, 60)
        again.append(slow_index(ratings[i], score[i]))
    assert found["index"] == pytest.approx(slow_index(ratings, score))
    assert found["se_cases"] == pytest.approx(np.std(again, ddof=1), rel=0.08)
    assert found["ci_cases"] == pytest.approx(np.quantile(again, [0.025, 0.975]), abs=0.02)

    left_out = [slow_index(np.delete(ratings, j, 1), score) for j in range(4)]
    v_readers = 3 / 4 * np.sum((np.array(left_out) - np.mean(left_out)) ** 2)
    v_cases = found["se_cases"] ** 2
    assert found["se_readers"] == pytest.approx(np.sqrt(v_readers))
    df = (v_cases + v_readers) ** 2 / (v_cases**2 / 59 + v_readers**2 / 3)
    assert found["df"] == pytest.approx(df)
    half = t_dist.ppf(0.975, df) * np.sqrt(v_cases + v_readers)
    assert found["ci_readers"] == pytest.approx([found["index"] - half, found["index"] + half])


def test_verdict_uses_the_wide_interval():
    base = dict(index=0.0, margin=0.05, n_clusters=100, se_cases=0.01, ci_cases=[-0.02, 0.02])
    assert verdict(dict(base, ci_readers=[-0.04, 0.04])) == "within margin"
    assert verdict(dict(base, ci_readers=[-0.09, 0.04])) == "not settled"
    assert verdict(dict(base, ci_readers=[-0.09, -0.06])) == "worse than margin"
    assert verdict(dict(base, ci_readers=[-0.04, 0.04], n_clusters=9)) == "too few cases"
    assert verdict(dict(base, ci_readers=[0.0, 0.0], se_cases=0.0)) == "no variation"
    assert verdict(dict(base, ci_readers=None)) == "too few readers"
    assert verdict(dict(base, index=None)) == "too little overlap"


def test_a_cut_off_includes_its_own_value():
    found = one_more_reader([[2, 1], [2, 3]], [3, 3], kind="cutoff", cutoff=2)
    assert found["algorithm_reader"] == pytest.approx(0.75)
    assert found["reader_reader"] == pytest.approx(0.5)


def test_perfect_agreement_in_a_few_cases_is_not_a_pass():
    few = one_more_reader(np.tile([[0], [1]], (2, 3)), [0, 1, 0, 1])
    many = one_more_reader(np.tile([[0], [1]], (20, 3)), [0, 1] * 20)
    assert (few["verdict"], many["verdict"]) == ("too few cases", "no variation")


def test_planning_values_split_case_noise_from_reader_habits():
    """Readers with the same habits differ only by chance, so on average little should stay."""
    kept = np.zeros((8, 3))
    for seed in range(8):
        rng = np.random.default_rng(seed)
        hidden = sim.hidden_values(rng, 300)
        alike = sim.panel(rng, hidden, [sim.Habit()] * 5)
        varied = sim.panel(rng, hidden, [sim.Habit(shift=s) for s in (-0.8, -0.4, 0, 0.4, 0.8)])
        score = sim.score(rng, hidden, sim.Habit(shift=0.3))
        kept[seed] = [
            one_more_reader(alike, score, reps=300)["se_readers"],
            planning_values(alike, score)["se_readers"],
            planning_values(varied, score)["se_readers"],
        ]
    raw, same, different = (kept**2).mean(0)
    assert same < 0.4 * raw
    assert different > 20 * same


def test_missing_scores_are_left_out_of_the_pairs():
    ratings = [[1, 1, np.nan], [0, np.nan, np.nan], [2, 2, 2]]
    found = one_more_reader(ratings, [1, 0, 2])
    assert found["n"] == 2  # the second case has no pair of readers
    assert found["index"] == pytest.approx(0)


def test_numbers_use_the_gap_in_points():
    found = one_more_reader([[10, 20], [30, 40]], [15, 35], kind="gap")
    assert found["algorithm_reader"] == pytest.approx(-5)
    assert found["reader_reader"] == pytest.approx(-10)
    assert found["ci_readers"] is None  # two readers cannot speak for other readers
    assert found["verdict"] == "too few readers"


def test_large_samples_reach_the_true_index():
    rng = np.random.default_rng(3)
    algorithm = sim.Habit(shift=0.5, noise=0.5)
    hidden = sim.hidden_values(rng, 20000)
    shifts = 0.3 * norm.ppf((np.arange(100) + 0.5) / 100)  # an even spread of people
    ratings = sim.panel(rng, hidden, [sim.Habit(shift=s) for s in shifts])
    score = sim.score(rng, hidden, algorithm)
    against = (score[:, None] == ratings).mean()
    counts = (ratings[:, :, None] == np.arange(4)).sum(1)
    between = ((counts * (counts - 1)).sum(1) / (100 * 99)).mean()
    assert against - between == pytest.approx(sim.true_index(algorithm), abs=0.008)


def test_whole_slides_are_resampled_together():
    rng = np.random.default_rng(4)
    ratings = np.repeat(rng.integers(0, 3, (20, 4)), 10, axis=0)  # ten copies of each case
    score = np.repeat(rng.integers(0, 3, 20), 10)
    alone = one_more_reader(ratings, score)
    grouped = one_more_reader(ratings, score, clusters=np.repeat(np.arange(20), 10))
    assert grouped["index"] == pytest.approx(alone["index"])
    assert grouped["se_cases"] > 2.5 * alone["se_cases"]  # about sqrt(10)


def test_wider_interval_keeps_its_promise_and_the_narrow_one_does_not():
    """200 simulated studies of an algorithm that is exactly at the margin."""
    rng = np.random.default_rng(11)
    algorithm = sim.algorithm_with_index(-0.05)
    wrong = np.zeros(2)
    for s in range(200):
        hidden = sim.hidden_values(rng, 200)
        ratings = sim.panel(rng, hidden, sim.draw_habits(rng, 5))
        found = one_more_reader(ratings, sim.score(rng, hidden, algorithm), reps=300, seed=s)
        wrong += [found["ci_cases"][0] > -0.05, found["ci_readers"][0] > -0.05]
    assert wrong[1] / 200 < 0.07
    assert wrong[0] / 200 > 0.12


def test_good_algorithms_do_pass():
    """An interval that is far too wide would be safe and useless."""
    rng = np.random.default_rng(12)
    algorithm = sim.algorithm_with_index(0.0)
    passed = 0
    for s in range(150):
        hidden = sim.hidden_values(rng, 400)
        ratings = sim.panel(rng, hidden, sim.draw_habits(rng, 10))
        found = one_more_reader(ratings, sim.score(rng, hidden, algorithm), reps=300, seed=s)
        passed += found["verdict"] == "within margin"
    assert 0.35 < passed / 150 < 0.65  # results/interval_check.json has 0.50


def test_resampler_draws_as_often_as_it_should():
    counts = Resampler(np.arange(50), reps=4000).counts
    assert (counts.sum(1) == 50).all()
    assert counts.var() == pytest.approx(1 - 1 / 50, abs=0.03)


def test_every_reader_takes_the_seat_once():
    rng = np.random.default_rng(6)
    hidden = sim.hidden_values(rng, 300)
    habits = [sim.Habit(), sim.Habit(), sim.Habit(), sim.Habit(shift=1.5)]
    found = every_reader_as_candidate(sim.panel(rng, hidden, habits))
    assert len(found) == 4
    assert min(range(4), key=lambda j: found[j]["index"]) == 3  # the odd one out
