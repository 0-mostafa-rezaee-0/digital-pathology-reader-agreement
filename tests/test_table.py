import json

import numpy as np
import pytest

from reader_agreement import analyze, from_rows, read_csv
from reader_agreement.cli import main


def test_columns_are_recognized_and_gaps_kept():
    table = from_rows([["Case ID", "Slide", "A", "B", "AI score"],
                       ["1", "s2", "10", "NA", "12"], ["2", "s1", "20", "25", ""]])
    assert table.readers == ["A", "B"]
    assert np.isnan(table.ratings[0, 1]) and np.isnan(table.algorithm[1])
    assert table.clusters.tolist() == [1, 0]
    assert table.labels is None


def test_category_names_are_put_in_order():
    table = from_rows([["case", "A", "B"], ["1", "2+", "0"], ["2", "1+", "10"]])
    assert table.labels == ["0", "1+", "2+", "10"]
    named = from_rows([["case", "A", "B"], ["1", "low", "high"]], order=["low", "high"])
    assert named.ratings.tolist() == [[0, 1]]


@pytest.mark.parametrize(
    "rows, message",
    [
        ([["case", "A", "B"]], "at least one case"),
        ([["case", "A"], ["1", "2"]], "two reader columns"),
        ([["case", "A", "A"], ["1", "2", "3"]], "same name"),
        ([["case", "A", "B"], ["1", "2"]], "Row 2 has 2 cells"),
    ],
)
def test_bad_tables_say_what_is_wrong(rows, message):
    with pytest.raises(ValueError, match=message):
        from_rows(rows)


def test_columns_that_are_not_readers():
    table = from_rows([["case", "slide", "patient", "age", "A", "B", "C"],
                       ["1", "s1", "p1", "50", "1", "2", ""], ["2", "s2", "p2", "60", "2", "2", ""]])
    assert table.readers == ["A", "B"]
    assert table.ignored == ["patient", "age", "C"]
    chosen = from_rows([["case", "A", "B", "C"], ["1", "1", "2", "3"]], readers=["A", "C"])
    assert chosen.readers == ["A", "C"]


def test_decimal_commas_and_limits():
    table = from_rows([["case", "A", "B"], ["1", "12,5", "3"], ["2", "7", "-0,5"]])
    assert table.labels is None and table.ratings.tolist() == [[12.5, 3], [7, -0.5]]
    with pytest.raises(ValueError, match='"<1" is not a number'):
        from_rows([["case", "A", "B"], ["1", "<1", "3"]])
    for odd in ("1_0", "0x10", "inf"):
        assert from_rows([["case", "A", "B"], ["1", odd, "3"]]).labels is not None


def test_words_are_never_treated_as_numbers():
    with pytest.raises(ValueError, match="words"):
        analyze(from_rows([["case", "A", "B"], ["1", "low", "high"], ["2", "low", "low"]]), kind="numbers")


def test_unused_steps_of_the_scale_still_count():
    """0, 1, 3 is a scale from 0 to 3. The step from 1 to 3 is two steps long."""
    rows = [["case", "A", "B"]] + [[str(i), a, b] for i, (a, b) in enumerate(["01", "13", "33", "00", "11", "31"])]
    found = analyze(from_rows(rows))
    assert found["labels"] == ["0", "1", "2", "3"]


def test_readers_who_never_met_do_not_stop_the_report():
    rng = np.random.default_rng(1)
    rows = [["case", "A", "B", "C", "D"]]
    for i in range(40):
        row = [str(v) for v in rng.integers(0, 3, 4)]
        row[2:] = ["", ""] if i % 2 else row[2:]
        row[:2] = row[:2] if i % 2 else ["", ""]
        rows.append([str(i), *row])
    found = analyze(from_rows(rows))
    assert {r["verdict"] for r in found["readers_as_candidates"]} == {"too little overlap"}


def test_one_slide_is_refused():
    with pytest.raises(ValueError, match="one slide"):
        analyze(from_rows([["case", "slide", "A", "B"], ["1", "s", "1", "2"], ["2", "s", "2", "2"]]))


def test_identical_scores_are_refused():
    with pytest.raises(ValueError, match="Every score is the same"):
        analyze(from_rows([["case", "A", "B"], ["1", "2", "2"], ["2", "2", "2"]]))


def test_command_line(tmp_path, capsys):
    path = tmp_path / "scores.csv"
    path.write_text("case;A;B;C;algorithm\n1;0;0;1+;0\n2;1+;1+;1+;1+\n3;2+;1+;2+;2+\n4;0;0;0;1+\n")
    assert read_csv(path).labels == ["0", "1+", "2+"]
    assert main([str(path), "--cutoff", "1+", "--reps", "50"]) == 0
    found = json.loads(capsys.readouterr().out)
    assert found["cutoff"]["cutoff"] == 1.0
    assert found["one_more_reader"]["n"] == 4
    with pytest.raises(SystemExit):
        main([str(tmp_path / "missing.csv")])
