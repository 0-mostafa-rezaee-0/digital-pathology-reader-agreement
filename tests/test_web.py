"""The browser code must give the same answers as the Python package."""

import json
import math

import numpy as np
import pytest
from conftest import EXAMPLES
from scipy import stats as sp

from reader_agreement import analyze, from_rows, read_csv
from reader_agreement import planner as plan
from reader_agreement.cli import clean
from reader_agreement.rng import uniform


def same(ours, theirs, path=""):
    if isinstance(ours, dict):
        assert set(ours) == set(theirs), path
        for key in ours:
            same(ours[key], theirs[key], f"{path}/{key}")
    elif isinstance(ours, list | tuple):
        assert len(ours) == len(theirs), path
        for i, (a, b) in enumerate(zip(ours, theirs, strict=True)):
            same(a, b, f"{path}[{i}]")
    elif isinstance(ours, float):
        assert theirs is not None and math.isclose(ours, theirs, rel_tol=1e-8, abs_tol=1e-8), (
            f"{path}: {ours} and {theirs}"
        )
    else:
        assert ours == theirs, path


JOBS = [
    ("her2_gastric.csv", {}),
    ("her2_gastric.csv", dict(cutoff=2.0, margin=0.08)),
    ("til_readers.csv", {}),
    ("til_readers.csv", dict(cutoff=11.0)),
    ("til_experts.csv", {}),
    ("cat_lamina_propria.csv", {}),
    ("cat_epithelium.csv", dict(cutoff=5.0)),
    ("voices_simulated.csv", {}),
    ("voices_simulated.csv", dict(cutoff=50.0, seed=9)),
]


@pytest.mark.parametrize("name, options", JOBS)
def test_full_report(browser, name, options):
    text = (EXAMPLES / name).read_text()
    [found] = browser(("analyzeText", [text, dict(options, reps=300)]))
    same(clean(analyze(read_csv(EXAMPLES / name), reps=300, **options)), found, name)


def test_messy_table(browser):
    rows = [["case", "A", "B", "C", "model"]]
    rng = np.random.default_rng(8)
    names = ["0", "1+", "2+", "3+", "NA"]
    for i in range(40):
        rows.append([str(i), *(names[j] for j in rng.choice(5, 4, p=[0.3, 0.3, 0.2, 0.1, 0.1]))])
    text = "\ufeff" + "\r\n".join(";".join(f'"{c}"' for c in row) for row in rows) + "\r\n\r\n"
    [found] = browser(("analyzeText", [text, dict(reps=200)]))
    same(clean(analyze(from_rows(rows), reps=200)), found)


def table_text(rows):
    return "\n".join(",".join(f'"{c}"' for c in row) for row in rows)


ODD = {
    "two readers per case": [["case", "A", "B", "C", "D"]]
    + [[str(i), *(["1", str(i % 3), "", ""] if i % 2 else ["", "", "2", str(i % 3)])] for i in range(30)],
    "an empty column": [["case", "A", "B", "C", "algorithm"]] + [[str(i), str(i % 2), "1", "", "1"] for i in range(12)],
    "an algorithm that never overlaps": [["case", "A", "B", "C", "ai"]]
    + [[str(i), str(i % 3), "1", "2", ""] for i in range(12)] + [["x", "", "", "", "1"]],
    "perfect agreement": [["case", "A", "B", "C", "ai"]] + [[str(i)] + [str(i % 2)] * 4 for i in range(20)],
    "decimal commas": [["case", "A", "B", "C"]] + [[str(i), f"{i},5", f"{i + 1}", f"{i - 1},25"] for i in range(20)],
    "one slide": [["case", "slide", "A", "B"], ["1", "s", "1", "2"], ["2", "s", "2", "2"]],
    "a limit": [["case", "A", "B"], ["1", "<1", "2"], ["2", "3", "2"]],
    "gaps in the scale": [["case", "A", "B", "ai"]] + [[str(i), "013"[i % 3], "013"[i % 2], "2"] for i in range(15)],
    "too many words": [["case", "A", "B"]] + [[str(i), f"w{i}", "x"] for i in range(20)],
    "other columns": [["case", "patient", "age", "A", "B", "C"]]
    + [[str(i), f"p{i}", "50", str(i % 2), "1", "0"] for i in range(20)],
}


@pytest.mark.parametrize("rows", ODD.values(), ids=ODD.keys())
def test_odd_tables_get_the_same_answer(browser, rows):
    [found] = browser(("analyzeText", [table_text(rows), dict(reps=200)]))
    try:
        expected = clean(analyze(from_rows(rows), reps=200))
    except ValueError as error:
        expected = dict(error=str(error))
    same(expected, found)


def test_random_numbers_and_quantiles(browser):
    jobs = [("fQuantile", [p, a, b]) for p in (0.025, 0.5, 0.975)
            for a, b in [(5, 15), (459, 6426), (14, 12.3), (2, 900.5)]]
    jobs += [("tQuantile", [p, df]) for p in (0.025, 0.9, 0.975) for df in (2, 7.4, 60, 1e6)]
    jobs += [("normalQuantile", [p]) for p in (0.001, 0.2, 0.5, 0.8, 0.975)]
    expected = [getattr(sp, dict(f="f", t="t", n="norm")[name[0]]).ppf(*args)
                for name, args in jobs]
    assert browser(*jobs) == pytest.approx(expected, rel=1e-8, abs=1e-12)
    assert 0.49 < uniform(1, 100_000).mean() < 0.51


def test_planner(browser):
    jobs = [
        ("casesForProportion", [0.9, 0.05]), ("casesForKappa", [0.6, 0.3, 0.1]),
        ("casesForIcc", [0.9, 2, 0.05]), ("casesForLimits", [0.3]),
        ("casesForOneMoreReader", [dict(sdPerCase=0.4, margin=0.05, seReaders=0.01)]),
        ("casesForOneMoreReader", [dict(sdPerCase=0.4, margin=0.05, seReaders=0.05)]),
        ("kappaModel", [-0.9, 0.1]),
    ]  # fmt: skip
    found = browser(*jobs)
    assert found[:6] == [
        plan.cases_for_proportion(0.9, 0.05), plan.cases_for_kappa(0.6, 0.3, 0.1),
        plan.cases_for_icc(0.9, 2, 0.05), plan.cases_for_limits(0.3),
        plan.cases_for_one_more_reader(0.4, 0.05, se_readers=0.01), None,
    ]  # fmt: skip
    assert "impossible" in found[6]["error"]


@pytest.mark.parametrize(
    "text, message",
    [("", "header row"), ("case,A,B\n1,2", "Row 2 has 2 cells"), ("case,A\n1,2", "two reader"),
     ('case,A,B\n"1,2,3', "never closed"), ("a,a,b\n1,2,3", "same name")],
)
def test_bad_tables_give_a_message(browser, text, message):
    [found] = browser(("analyzeText", [text]))
    assert message in found["error"]


def test_examples_hold_no_personal_columns():
    for path in EXAMPLES.glob("*.csv"):
        header = path.read_text().split("\n", 1)[0].lower()
        assert not {"age", "sex"} & set(header.split(",")), path
    assert json.dumps(sorted(p.name for p in EXAMPLES.glob("*.csv")))
