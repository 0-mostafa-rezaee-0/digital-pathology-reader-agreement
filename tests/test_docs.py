"""The documents must quote the numbers that the results hold."""

import json
import re

import pytest
from conftest import ROOT

LESSON = re.sub(r"\s+", " ", (ROOT / "docs" / "lesson.md").read_text())
README = re.sub(r"\s+", " ", (ROOT / "README.md").read_text())


def load(name):
    return json.loads((ROOT / "results" / name).read_text())


def pct(v):
    return f"{100 * v:.0f}%"


def test_her2_numbers():
    her2 = load("her2_gastric.json")
    g, seats = her2["groups"], her2["readers_in_the_seat"]["2+ or more"]
    for text in (LESSON, README):
        assert f"{pct(min(g['share_many']))} to {pct(max(g['share_many']))}" in text
        assert f"{pct(min(g['share_few']))} to {pct(max(g['share_few']))}" in text
        assert pct(g["agreement_across"]) in text
        assert f"{pct(g['agreement_within_few'])}" in text and f"{pct(g['agreement_within_many'])}" in text
    passed = [r["reader"] for r in seats if r["verdict"] == "within margin"]
    assert len(passed) == 9 and "Nine of fifteen pass" in LESSON and "Six of 15" in README
    assert not set(passed) & set(g["few_positives"])
    ten = next(r for r in her2["against_one_reference"] if r["reader"] == "Pathologist 10")
    assert [f"{v:.2f}" for v in ten["weighted_kappa"]] == ["0.35", "0.86"]
    panel = next(r for r in her2["small_panels"]["rows"] if r["reader"] == "Pathologist 10")
    assert panel["panels"] == 364 and "all 364 possible panels" in LESSON
    assert f"{100 * panel['lowest']:.0f} to +{100 * panel['highest']:.0f} points" in LESSON
    assert f"With {pct(panel['share_above_minus_margin'])} of the panels" in LESSON


def test_lymphocyte_numbers():
    tils = load("tils.json")
    where = tils["same_regions"]
    everywhere, there = where["five readers, all their regions"], where["five readers, the experts' regions"]
    for a, b, line in (
        ("0.60", "0.63", "| ICC(2,1) | {} | {} |"),
        ("12", "24", "| Spread between regions (standard deviation) | {} points | {} points |"),
        ("27", "51", "| Gap between two readers, 95% limit | {} points | {} points |"),
    ):
        assert line.format(a, b) in LESSON
    assert [f"{d['icc21']:.2f}" for d in (everywhere, there)] == ["0.60", "0.63"]
    assert [f"{d['spread']:.0f}" for d in (everywhere, there)] == ["12", "24"]
    assert [f"{d['gap_limit']:.0f}" for d in (everywhere, there)] == ["27", "51"]
    assert [pct(d["share_of_gaps_inside_limit"]) for d in (everywhere, there)] == ["93%", "95%"]
    both = [where[f"{who}, regions scored by all eleven"] for who in ("six experts", "five readers")]
    assert both[0]["regions_scored_by_all"] == 30 and "On the 30 regions that all eleven scored" in LESSON
    assert "{:.2f} against {:.2f}, and {:.0f} points against {:.0f}".format(
        both[0]["icc21"], both[1]["icc21"], both[0]["gap_limit"], both[1]["gap_limit"]) in LESSON  # fmt: skip
    for low, high in tils["resampling"].values():
        assert f"between {low:.2f} and {high:.2f}" in LESSON
    five = tils["groups"]["five readers"]
    forty = five["cutoffs"]["more than 40%"]
    assert pct(forty["percent_agreement"]["value"]) == "94%"
    assert f"only {forty['fleiss_kappa']['value']:.2f}" in LESSON
    pair = five["pairs"][0]
    assert f"{pair['pearson']:.2f}" == "0.72" and pair["n"] == 510


def test_planning_numbers():
    rows = {r["readers"]: r for r in load("her2_gastric.json")["plan"]["rows"]}
    assert rows[3]["draws"] == 100
    assert f"In {100 - 100 * rows[3]['possible']:.0f} of 100 draws" in LESSON
    assert f"still {100 - 100 * rows[14]['possible']:.0f} of 100" in LESSON


def test_stored_results_come_from_this_code():
    """A few key numbers, computed again."""
    from reader_agreement import one_more_reader, read_csv

    table = read_csv(ROOT / "web" / "examples" / "her2_gastric.csv", algorithm="Pathologist 6")
    fresh = one_more_reader(table.ratings, table.algorithm, "cutoff", 2.0)
    stored = load("her2_gastric.json")["readers_in_the_seat"]["2+ or more"][5]
    for key in ("index", "ci_cases", "ci_readers", "se_readers", "verdict"):
        assert stored[key] == pytest.approx(fresh[key]) if key != "verdict" else stored[key] == fresh[key]


@pytest.mark.parametrize("readers, cases", [(3, 100), (3, 400), (5, 400), (10, 400)])
def test_false_pass_table(readers, cases):
    [row] = [
        r for r in load("interval_check.json")["rows"]
        if (r["world"], r["readers"], r["cases"], r["true_index"]) == ("bell curve", readers, cases, -0.05)
    ]  # fmt: skip
    line = f"| {readers} readers, {cases} cases | {pct(row['passed_cases_only'])} | {pct(row['passed_with_readers'])} |"
    assert line in LESSON


def test_sources_exist_and_links_resolve_inside_the_folder():
    used = {int(n) for group in re.findall(r"\[(\d+(?:, \d+)*)\]", LESSON) for n in group.split(", ")}
    listed = {int(n) for n in re.findall(r"^(\d+)\. ", (ROOT / "docs" / "sources.md").read_text(), re.M)}
    assert used <= listed
    for page in ROOT.rglob("*.md"):
        if "node_modules" in page.parts or ".venv" in page.parts:
            continue
        for link in re.findall(r"\]\(([^)#]+)\)", page.read_text()):
            if not link.startswith("http"):
                assert (page.parent / link).exists(), f"{page.name}: {link}"


def test_every_folder_has_a_readme():
    folders = {p.parent for p in ROOT.rglob("*") if p.is_file()}
    skip = (".git", "node_modules", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache", ".egg-info")
    for folder in folders:
        if not any(s in part for part in folder.parts for s in skip):
            assert (folder / "README.md").exists(), folder


def test_model_numbers():  # fmt: skip
    cats = load("cat_lymphocytes.json")
    lamina, surface = (cats["counts"][p] for p in ("lamina propria", "epithelium"))
    a, b = lamina["seats"][0], surface["seats"][0]
    show = lambda v: f"{round(v, 2) + 0:.2f}"  # noqa: E731
    span = lambda r: " to ".join(show(v) for v in r["ci_readers"])  # noqa: E731
    for line in (
        "| Two pathologists differ, on average, by | {:.1f} cells | {:.1f} cells |".format(
            -a["reader_reader"], -b["reader_reader"]),
        "| The model differs from a pathologist by | {:.1f} cells | {:.1f} cells |".format(
            -a["algorithm_reader"], -b["algorithm_reader"]),
        f"| Index, in cells | {show(a['index'])} | {show(b['index'])} |",
        f"| Interval, other readers too | {span(a)} | {span(b)} |",
        f"| Margin | {lamina['margin']:.2f} | {surface['margin']:.2f} |",
        f"| Result | {a['verdict']} | {b['verdict']} |",
    ):
        assert line in LESSON, line
    assert f"from {show(a['ci_cases'][0])} to {show(a['ci_cases'][1])}" in LESSON
    c, d = (cats["same_cells"][p]["limits"]["3.5"][0] for p in ("lamina propria", "epithelium"))
    span = lambda r: " to ".join(f"{100 * v:.1f}" for v in r["ci_readers"])  # noqa: E731
    for line in (
        f"| Regions used | {c['n']} | {d['n']} |",
        f"| Two pathologists mark the same cells | {pct(c['reader_reader'])} | {pct(d['reader_reader'])} |",
        f"| The model and a pathologist | {pct(c['algorithm_reader'])} | {pct(d['algorithm_reader'])} |",
        f"| Index, in points | {100 * c['index']:.1f} | {100 * d['index']:.1f} |",
        f"| Interval, other readers too | {span(c)} | {span(d)} |",
    ):
        assert line in LESSON, line
    assert (c["verdict"], d["verdict"]) == ("within margin", "not settled")
    either = cats["partner_in_either_layer"]["epithelium"][0]
    assert f"the index is still {100 * either['index']:.1f}" in LESSON and either["verdict"] == "not settled"
    fewer = cats["without_the_outsiders"]["lamina propria"]
    start = f"the index is {100 * fewer['index']:.1f}, the interval starts at {100 * fewer['ci_readers'][0]:.1f}"
    assert start in LESSON and fewer["verdict"] == "not settled"
    empty = cats["empty_counts_as_agreement"]
    assert [empty[p]["verdict"] for p in ("lamina propria", "epithelium")] == ["within margin", "not settled"]
    crowd = [cats["against_majority"][p] for p in ("epithelium", "lamina propria")]
    assert [pct(m["model_against_all_eleven"]) for m in crowd] == ["67%", "70%"]  # as the authors print
    assert [pct(m["mean_pathologist"]) for m in crowd] == ["75%", "75%"]
    for m in crowd:  # behind most people
        assert sum(v > m["model_against_all_eleven"] for v in m["pathologists_against_other_ten"]) >= 9
    for r in (c, d):
        assert f"{100 * r['index']:.1f} ({span(r)}), margin 5" in README
    for r, part in ((a, lamina), (b, surface)):
        low, high = (show(v) for v in r["ci_readers"])
        assert f"{show(r['index'])} ({low} to {high}), margin {part['margin']:.2f}" in README
    grade = [cats["grades"][p]["seats"][0]["index"] for p in ("lamina propria", "epithelium")]
    assert f"{100 * grade[0]:.1f} points in the lamina propria and {100 * grade[1]:.1f} in the epithelium" in LESSON
    shares = [v for k, v in cats["grades"]["epithelium"]["moderate_or_marked"].items() if k != "algorithm"]
    assert (pct(min(shares)), pct(max(shares))) == ("21%", "80%")
    assert f"{lamina['correlation_with_median']:.2f}" == "0.90" and pct(lamina["algorithm_above_median"]) == "69%"
    at_margin, equal = load("count_interval_check.json")["rows"]
    assert f"passed only {pct(equal['passed_with_readers'])} of the time" in LESSON
    assert f"passed {pct(at_margin['passed_with_readers'])} of the time with the wide interval" in LESSON
    assert f"{pct(at_margin['passed_cases_only'])} with the narrow one" in LESSON
