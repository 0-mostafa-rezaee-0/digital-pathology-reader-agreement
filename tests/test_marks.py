"""Matching marks, the test on marks, and the results for the real model."""

import csv
import json

import numpy as np
import pytest
from conftest import EXAMPLES, ROOT

from reader_agreement import one_more_reader, read_csv
from reader_agreement.marks import f1, f1_table, majority, matched
from reader_agreement.one_more_reader import PairCredit, credit, seat_test

CATS = json.loads((ROOT / "results" / "cat_lymphocytes.json").read_text())


def test_pairs_are_one_to_one():
    assert matched([(0, 0), (1, 0)], [(0.5, 0)], 1) == 1  # one mark cannot serve two
    # The nearest neighbor of the middle mark is taken by greedy matching, which would lose a pair.
    assert matched([(0, 0), (2, 0)], [(1.1, 0), (3.5, 0)], 1.6) == 2
    assert matched([], [(0, 0)], 1) == 0
    assert matched([(0, 0)], [(3, 4)], 5) == 1 and matched([(0, 0)], [(3, 4)], 4.99) == 0


def test_f1_by_hand():
    a, b = [(0, 0), (10, 0), (20, 0)], [(0, 1), (50, 0)]
    assert f1(a, b, 2) == pytest.approx(2 * 1 / 5) == f1(b, a, 2)
    assert f1(a, [], 2) == 0 and np.isnan(f1([], [], 2))


def test_same_count_can_mean_other_cells():
    """The reason for this file: counts agree perfectly, marks not at all."""
    marks = [[[(i, 0), (i, 5)], [(i, 50), (i, 55)]] for i in range(5)]
    assert all(len(a) == len(b) for a, b in marks)
    assert np.all(f1_table(marks, 3.5)[:, 0, 1] == 0)


def test_ready_made_credits_give_the_same_answer_as_scores():
    table = read_csv(EXAMPLES / "cat_epithelium.csv")
    everyone = np.column_stack([table.ratings, table.algorithm])
    credits = credit(everyone[:, :, None], everyone[:, None, :], "gap")
    ours = seat_test(PairCredit.from_credits(credits, 11), "gap", margin=0.5, reps=300)
    direct = one_more_reader(table.ratings, table.algorithm, "gap", margin=0.5, reps=300)
    assert ours == pytest.approx(direct)


def test_index_on_marks_by_hand():
    """Readers A and B mark the same cell, C another one. The model marks the cell of A and B."""
    cell, other = [(0.0, 0.0)], [(30.0, 0.0)]
    credits = f1_table([[cell, cell, other, cell]] * 12, 3.5)
    found = seat_test(PairCredit.from_credits(credits, 3), "f1", reps=50)
    assert found["algorithm_reader"] == pytest.approx(2 / 3)
    assert found["reader_reader"] == pytest.approx(1 / 3)


def test_marks_and_counts_are_the_same_data():
    with open(ROOT / "data" / "cat_marks.csv", encoding="utf-8") as f:
        marks = list(csv.DictReader(f))
    assert len(marks) == 22041 and len({tuple(m.values()) for m in marks}) == 22041
    people = sum(m["rater"] != "algorithm" for m in marks)
    assert people == 19824  # the total that the authors' own file holds
    for place in ("epithelium", "lamina propria"):
        table = read_csv(EXAMPLES / f"cat_{place.replace(' ', '_')}.csv")
        for j, name in enumerate([*table.readers, "algorithm"]):
            column = table.algorithm if name == "algorithm" else table.ratings[:, j]
            assert column.sum() == sum((m["rater"], m["place"]) == (name, place) for m in marks)


def test_agreement_that_the_authors_print():
    grades = CATS["grades"]
    kappas = [grades[p]["linear_kappa_between_readers"] for p in grades]
    assert round(min(k[0] for k in kappas), 2) == 0.11 and round(max(k[2] for k in kappas), 2) == 0.64
    assert [grades[p]["all_readers_agree"] for p in ("epithelium", "lamina propria")] == [3, 1]


def test_stored_result_comes_from_this_code():
    table = read_csv(EXAMPLES / "cat_lamina_propria.csv")
    stored = CATS["counts"]["lamina propria"]["seats"][0]
    fresh = one_more_reader(table.ratings, table.algorithm, "gap", margin=stored["margin"])
    assert stored == pytest.approx(fresh | dict(rater="algorithm"))


def test_majority_by_hand():
    one, two, three = [(0, 0, "x"), (9, 9, "x")], [(1, 0, "x")], [(0.5, 0, "y"), (0.6, 0, "y")]
    [found] = majority([one, two, three])  # (9, 9) has one vote; two marks of one rater are one vote
    assert found[2] in "xy" and found[0] == pytest.approx((0 + 1 + 0.5 + 0.6) / 4)
    assert majority([one, [], []]) == [] and majority([[], []]) == []
