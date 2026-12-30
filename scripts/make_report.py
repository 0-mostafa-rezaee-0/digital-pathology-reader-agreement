"""Turn results/*.json into results/summary.md and the figures.

    python scripts/analyze_real_data.py
    python scripts/analyze_algorithm.py
    python scripts/check_interval.py --studies 2000
    python scripts/check_count_interval.py
    python scripts/make_report.py
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from reader_agreement import read_csv  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
BLUE, ORANGE, GRAY, INK, SOFT = "#257de0", "#f47230", "#9a9a9a", "#191919", "#666666"
plt.rcParams.update(
    {
        "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "svg.fonttype": "none",
        "axes.edgecolor": SOFT, "xtick.color": SOFT, "ytick.color": INK, "axes.labelcolor": SOFT,
        "figure.dpi": 150, "savefig.bbox": "tight", "axes.titlesize": 11, "axes.titlelocation": "left",
    }
)  # fmt: skip


def load(name):
    return json.loads((RESULTS / name).read_text())


def pct(v, d=0):
    return f"{100 * v:.{d}f}%"


def ci(entry, show=lambda v: f"{v:.2f}", key="ci"):
    low, high = entry[key]
    return f"{show(entry['value'])} ({show(low)} to {show(high)})"


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def camps_figure(her2):
    groups = her2["groups"]
    shares = dict(zip(groups["few_positives"], groups["share_few"], strict=True))
    shares |= dict(zip(groups["many_positives"], groups["share_many"], strict=True))
    order = sorted(shares, key=shares.get)
    fig, ax = plt.subplots(figsize=(7, 4))
    for y, name in enumerate(order):
        color = ORANGE if name in groups["few_positives"] else BLUE
        ax.plot(100 * shares[name], y, "o", color=color, ms=8)
    ax.set_yticks(range(len(order)), order)
    ax.set_xlim(0, 100)
    ax.grid(axis="x", color="#e7e7e7")
    ax.set_xlabel("cases scored 2+ or 3+ (%)")
    ax.set_title("The same 460 cases, two kinds of reader")
    ax.text(43, 2, "five readers", color=INK)
    ax.text(73, 9, "ten readers", color=INK)
    fig.savefig(RESULTS / "fig_two_camps.png")
    plt.close(fig)


def seat_figure(her2):
    rows = sorted(her2["readers_in_the_seat"]["2+ or more"], key=lambda r: r["index"])
    fig, ax = plt.subplots(figsize=(7, 4.4))
    for y, r in enumerate(rows):
        ax.plot([100 * v for v in r["ci_readers"]], [y, y], color=GRAY, lw=1.5)
        ax.plot([100 * v for v in r["ci_cases"]], [y, y], color=BLUE, lw=5, solid_capstyle="round")
        ax.plot(100 * r["index"], y, "o", color=BLUE, mec="white", mew=1.5, ms=9)
    ax.axvline(0, color=SOFT, lw=1)
    ax.axvline(-5, color=SOFT, lw=1.2, ls="--")
    ax.text(-5.4, len(rows) - 0.3, "margin", ha="right", color=SOFT)
    ax.set_yticks(range(len(rows)), [r["reader"] for r in rows])
    ax.set_xlabel("index: change in agreement when this person replaces a reader (percentage points)")
    ax.set_title("Fifteen real pathologists take the algorithm's test (2+ or more)", pad=14)
    fig.savefig(RESULTS / "fig_people_take_the_test.png")
    plt.close(fig)


def correlation_figure():
    t = read_csv(ROOT / "web" / "examples" / "til_readers.csv")
    x = t.ratings[:, t.readers.index("pathologist5857")]
    y = t.ratings[:, t.readers.index("pathologist3254")]
    fig, ax = plt.subplots(figsize=(4.6, 4.4))
    ax.plot([0, 100], [0, 100], ls="--", color=SOFT, lw=1)
    ax.text(74, 78, "same score", color=SOFT, rotation=45, ha="center", va="bottom")
    ax.scatter(x, y, s=22, color=BLUE, alpha=0.35, lw=0)
    ax.set(xlim=(-2, 100), ylim=(-2, 100), xlabel="pathologist5857 (%)", ylabel="pathologist3254 (%)")
    ax.set_title("Correlation 0.72, yet 16 points apart")
    fig.savefig(RESULTS / "fig_correlation_is_not_agreement.png")
    plt.close(fig)


def promise_figure(check):
    rows = [r for r in check["rows"] if r["world"] == "bell curve" and r["true_index"] < 0]
    names = [f"{r['readers']} readers\n{r['cases']} cases" for r in rows]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    for i, r in enumerate(rows):
        ax.bar(i - 0.2, 100 * r["passed_cases_only"], 0.36, color=ORANGE, label="these readers only" if not i else None)
        ax.bar(i + 0.2, 100 * r["passed_with_readers"], 0.36, color=BLUE, label="other readers too" if not i else None)
    ax.axhline(2.5, color=INK, ls="--", lw=1, label="promised: 2.5%")
    ax.set_xticks(range(len(rows)), names)
    ax.set_ylabel("wrongly passed (%)")
    ax.legend(frameon=False, loc="upper right", ncols=3)
    ax.set_ylim(0, 40)
    ax.set_title("An algorithm exactly at the margin should almost never pass (simulated)")
    fig.savefig(RESULTS / "fig_false_passes.png")
    plt.close(fig)


def cat_panels(cats):
    """Four of the results for the model: two questions, two places in the tissue."""
    return [
        ("Lamina propria: how many cells?", cats["counts"]["lamina propria"], 1, "cells"),
        ("Epithelium: how many cells?", cats["counts"]["epithelium"], 1, "cells"),
        ("Lamina propria: the same cells?", same_limit(cats, "lamina propria"), 100, "points"),
        ("Epithelium: the same cells?", same_limit(cats, "epithelium"), 100, "points"),
    ]


def same_limit(cats, place, limit="3.5"):
    part = cats["same_cells"][place]
    return dict(margin=part["margin"], seats=part["limits"][limit])


def model_figure(cats):
    fig, axes = plt.subplots(2, 2, figsize=(9, 7.4))
    for ax, (title, part, times, unit) in zip(axes.flat, cat_panels(cats), strict=True):
        rows = sorted(part["seats"], key=lambda r: r["index"])
        for y, r in enumerate(rows):
            model = r["rater"] == "algorithm"
            ax.plot([times * v for v in r["ci_readers"]], [y, y], color=ORANGE if model else GRAY, lw=2.5 if model else 1.5)
            ax.plot(times * r["index"], y, "D" if model else "o", color=ORANGE if model else BLUE, mec="white", ms=9 if model else 7)
        ax.axvline(0, color=SOFT, lw=1)
        ax.axvline(-times * part["margin"], color=SOFT, lw=1.2, ls="--")
        ax.set_yticks(range(len(rows)), ["model" if r["rater"] == "algorithm" else r["rater"] for r in rows])
        ax.set_title(title)
        ax.set_xlabel(f"index ({unit}), dashed line: margin")
    fig.suptitle("A real model takes the test beside 11 pathologists (cat intestine, 105 regions)", x=0.02, ha="left")
    fig.tight_layout()
    fig.savefig(RESULTS / "fig_real_model.png")
    plt.close(fig)


def model_section(cats, count_check):
    def row(name, part, times, digits):
        r, people = part["seats"][0], part["seats"][1:]
        show = lambda v: f"{round(times * v, digits) + 0:.{digits}f}"  # noqa: E731, plus zero turns -0.0 into 0.0
        size = (lambda v: f"{abs(times * v):.1f}") if times == 1 else (lambda v: f"{times * v:.0f}%")
        return [name, size(r["algorithm_reader"]), size(r["reader_reader"]), show(r["index"]),
                " to ".join(show(v) for v in r["ci_cases"]), " to ".join(show(v) for v in r["ci_readers"]),
                f"{times * part['margin']:.{2 if times == 1 else 0}f}", r["verdict"],
                f"{sum(p['verdict'] == 'within margin' for p in people)} of 11"]  # fmt: skip

    def vary(r):
        low, high = (100 * v for v in r["ci_readers"])
        return f"{100 * r['index']:.1f} ({low:.1f} to {high:.1f}), {r['verdict']}"

    header = ["Where", "Model with a pathologist", "Two pathologists", "Index", "These readers only",
              "Other readers too", "Margin", "Result", "Pathologists who pass"]  # fmt: skip
    places = ("lamina propria", "epithelium")
    counts, grades = cats["counts"], cats["grades"]
    parts = ["## 4. A real algorithm (cat intestine, real)", "",
             "The slides are biopsies from **cats, not people**. 11 veterinary pathologists and a published model marked "
             "lymphocytes in one small region on each of 105 slides. The model was not built in this project.", "",
             "**How many cells?** The numbers are mean gaps between two counts, in cells.", "",
             table(header, [row(p, counts[p], 1, 2) for p in places]), "",
             "**The same cells?** F1: the share of marks that have a partner within the limit. Pairs of raters who both marked "
             "nothing are left out, which leaves 100 regions for the epithelium.", "",
             table(header, [row(f"{p}, {limit} micrometers", same_limit(cats, p, limit), 100, 1)
                            for p in (*places, "either") for limit in ("3.5", "5", "7")]), "",
             '"Either" pools both places. Most cells are in the lamina propria, so those rows mostly repeat it. The next table '
             "asks about each place alone, at 3.5 micrometers, in three other ways.", "",
             table(["Variation: index of the model, in points", *places],
                   [["As above", *(vary(same_limit(cats, p)["seats"][0]) for p in places)],
                    ["The partner may be labeled with the other place", *(vary(cats["partner_in_either_layer"][p][0]) for p in places)],
                    ["Two raters who mark nothing count as agreement", *(vary(cats["empty_counts_as_agreement"][p]) for p in places)],
                    ["Without the two pathologists who fit least", *(vary(cats["without_the_outsiders"][p])
                      + f" (without {' and '.join(cats['without_the_outsiders'][p]['left_out'])})" for p in places)]]), "",
             "**Against the majority.** Typical (median) F1 per region. A pathologist is compared with the majority of the other ten.", "",
             table(["Who", *places],
                   [["Model, against all eleven", *(pct(cats["against_majority"][p]["model_against_all_eleven"]) for p in places)],
                    ["Model, against ten", *(pct(cats["against_majority"][p]["model_against_ten"]) for p in places)],
                    ["Pathologists, mean", *(pct(cats["against_majority"][p]["mean_pathologist"]) for p in places)],
                    ["Pathologists, lowest and highest", *(" and ".join(pct(f(cats["against_majority"][p]["pathologists_against_other_ten"])) for f in (min, max)) for p in places)]]), "",
             "**Grade of the whole slide, moderate or marked?** Share of slides with the same answer. The model's density was "
             "cut into grades that are as common as the pathologists' grades. In the lamina propria the pathologists graded "
             "lymphocytes and plasma cells together; the model counts lymphocytes only.", "",
             table(header, [row(p, grades[p], 100, 1) for p in places]), "",
             "![A real model](fig_real_model.png)", "",
             table(["Lymphocytes per region", *places],
                   [["Mean over the 11 pathologists", *(f"{sum(v for k, v in counts[p]['mean_count'].items() if k != 'algorithm') / 11:.1f}" for p in places)],
                    ["Lowest and highest pathologist", *(" and ".join(f"{f(v for k, v in counts[p]['mean_count'].items() if k != 'algorithm'):.1f}" for f in (min, max)) for p in places)],
                    ["Model", *(f"{counts[p]['mean_count']['algorithm']:.1f}" for p in places)],
                    ["Model above the middle pathologist", *(pct(counts[p]["algorithm_above_median"]) for p in places)],
                    ["Correlation, model with one pathologist", *(" to ".join(f"{v:.2f}" for v in counts[p]["correlation_with_a_reader"]) for p in places)],
                    ["Correlation, model with the middle pathologist", *(f"{counts[p]['correlation_with_median']:.2f}" for p in places)],
                    ["ICC(2,1) of the pathologists", *(ci(counts[p]["report"]["numbers"]["icc"]["ICC(2,1)"], key="ci_resampled") for p in places)],
                    ["Grades: moderate or marked, over pathologists", *(f"{pct(min(v for k, v in grades[p]['moderate_or_marked'].items() if k != 'algorithm'))} to "
                      f"{pct(max(v for k, v in grades[p]['moderate_or_marked'].items() if k != 'algorithm'))}" for p in places)],
                    ["Grades: linear kappa between two pathologists", *(f"{grades[p]['linear_kappa_between_readers'][0]:.2f} to {grades[p]['linear_kappa_between_readers'][2]:.2f}" for p in places)],
                    ["Grades: slides on which all 11 agree", *(grades[p]["all_readers_agree"] for p in places)]]), "",
             "**Does the interval hold for counts?** (simulated)", "",
             table(["True index", "Readers", "Cases", "Passed, these readers only", "Passed, other readers too", "Interval holds the truth, wide"],
                   [[f"{r['true_index']:.0f} cells", r["readers"], r["cases"], pct(r["passed_cases_only"], 1),
                     pct(r["passed_with_readers"], 1), pct(r["covered_with_readers"], 1)] for r in count_check["rows"]]), "",
             f"{count_check['rows'][0]['studies']} simulated studies per row, margin 1 cell. A true index of -1 should pass in "
             "about 2.5% of studies. The interval was not simulated for F1.", ""]  # fmt: skip
    return parts


def summary(her2, tils, check, cats, count_check):
    full, cut = her2["full"], her2["cutoffs"]
    g = her2["groups"]
    parts = ["# Results", "",
             "Made by `scripts/make_report.py`. Brackets hold 95% intervals.", "",
             "## 1. HER2 in stomach cancer: 460 cases, 15 pathologists (real)", ""]  # fmt: skip
    c = full["categories"]
    parts += [
        table(["Measure, full scale 0 to 3+", "Value"], [
            ["Two readers give the same score", ci(c["percent_agreement"], pct)],
            ["All 15 give the same score", pct(c["all_agree"])],
            ["Fleiss' kappa", ci(c["fleiss_kappa"])],
            ["Gwet's AC1", ci(c["gwet_ac1"])],
            ["Weighted kappa, mean of 105 pairs", ci(c["mean_pairwise_weighted_kappa"])],
            *[[f, ci(full["numbers"]["icc"][f])] for f in ("ICC(2,1)", "ICC(3,1)", "ICC(2,k)", "ICC(3,k)")],
        ]), "",
        table(["Question", "Cases positive", "Two readers agree", "Kappa", "AC1", "Agree on yes", "Agree on no"], [
            [name, pct(v["positive_share"]), pct(v["percent_agreement"]["value"]),
             f"{v['fleiss_kappa']['value']:.2f}", f"{v['gwet_ac1']['value']:.2f}",
             pct(v["positive_agreement"]["value"]), pct(v["negative_agreement"]["value"])]
            for name, v in cut.items()]), "",
        f"**Two camps at 2+ or more.** {len(g['few_positives'])} readers "
        f"({', '.join(n.replace('Pathologist ', '') for n in g['few_positives'])}) call {pct(min(g['share_few']))} to "
        f"{pct(max(g['share_few']))} of cases positive. The other {len(g['many_positives'])} call "
        f"{pct(min(g['share_many']))} to {pct(max(g['share_many']))} positive. Agreement inside the camps is "
        f"{pct(g['agreement_within_few'])} and {pct(g['agreement_within_many'])}. Across them it is "
        f"{pct(g['agreement_across'])}. (The split is the largest gap in the shares, found after looking.)", "",
        "![Two camps](fig_two_camps.png)", "", "### Each pathologist in the algorithm's seat (margin 5 points)", "",
    ]  # fmt: skip
    seats = her2["readers_in_the_seat"]
    for name, rows in seats.items():
        count = {v: sum(r["verdict"] == v for r in rows) for v in ("within margin", "not settled", "worse than margin")}
        narrow = sum(r["ci_cases"][0] > -0.05 for r in rows)
        parts.append(f"- **{name}:** " + ", ".join(f"{v} {k}" for k, v in count.items())
                     + f". With the interval for these readers only, {narrow} of 15 would pass.")  # fmt: skip
    parts += ["", "![People take the test](fig_people_take_the_test.png)", "",
              table(["Pathologist", "Index at 2+ or more", "These readers only", "Other readers too", "Result",
                     "Weighted kappa with one other reader", "Panels of three that give better than -5"],
                    [[r["reader"].replace("Pathologist ", ""), f"{100 * r['index']:.1f}",
                      " to ".join(f"{100 * v:.1f}" for v in r["ci_cases"]),
                      " to ".join(f"{100 * v:.1f}" for v in r["ci_readers"]), r["verdict"],
                      " to ".join(f"{v:.2f}" for v in one["weighted_kappa"]), pct(p["share_above_minus_margin"])]
                     for r, one, p in zip(seats["2+ or more"], her2["against_one_reference"],
                                          her2["small_panels"]["rows"], strict=True)]), "",
              "### Planning a study like this one (margin 5 points, 80% power, true index 0)", "",
              f"{her2['plan']['rows'][0]['draws']} random draws of a candidate and a panel from the 15 pathologists. The planner "
              "works out how many cases would be needed, given how much the panel's members differ.", "",
              table(["Readers on the panel", "Draws in which some number of cases is enough", "Median cases in those draws",
                     "Median smallest margin that endless cases could settle"],
                    [[r["readers"], pct(r["possible"]), f"{r['median_cases_when_possible'] or 0:.0f}",
                      f"{100 * r['median_smallest_margin']:.0f} points"] for r in her2["plan"]["rows"]]), ""]  # fmt: skip

    parts += ["## 2. Stromal lymphocytes in breast cancer (real, FDA pilot study)", ""]
    groups = tils["groups"]
    rows = []
    for name, d in groups.items():
        n, rep = d["report"]["numbers"], d["report"]
        rows.append([name, f"{n['n']} of {rep['n_cases']}", rep["n_clusters"],
                     *(ci(n["icc"][f], key="ci_resampled") for f in ("ICC(2,1)", "ICC(3,1)", "ICC(2,k)"))])  # fmt: skip
    parts += ["Intervals draw whole slides and treat the readers as fixed.", "",
              table(["Group", "Regions scored by all", "Slides", "ICC(2,1)", "ICC(3,1)", "ICC(2,k)"], rows), "",
              "**The case mix moves the ICC.** The gap limit is 1.96 x sqrt(2) x the standard deviation of one reading.", "",
              table(["Who and where", "Regions scored by all", "ICC(2,1)", "Spread between regions (SD)", "Mean gap between two readers",
                     "95% gap limit", "Gaps inside the limit"],
                    [[name, d["regions_scored_by_all"], f"{d['icc21']:.2f}", f"{d['spread']:.0f}", f"{d['mean_gap']:.0f}",
                      f"{d['gap_limit']:.0f}", pct(d["share_of_gaps_inside_limit"])] for name, d in tils["same_regions"].items()]), "",
              "**Regions of one slide are alike.** ICC(3,1) of the five readers, 95% interval: "
              + ", ".join(f"{v[0]:.2f} to {v[1]:.2f} when {k} are drawn" for k, v in tils["resampling"].items()) + ".", ""]  # fmt: skip
    rows = []
    for name, d in groups.items():
        for question, v in d["cutoffs"].items():
            rows.append([name, question, pct(v["positive_share"]),
                         f"{pct(min(v['positive_share_per_reader']))} to {pct(max(v['positive_share_per_reader']))}",
                         ci(v["percent_agreement"], pct), ci(v["fleiss_kappa"]), ci(v["gwet_ac1"])])  # fmt: skip
    parts += [table(["Group", "Question", "Positive", "Range over readers", "Two readers agree", "Kappa", "AC1"], rows), "",
              table(["Pair of the five readers", "Regions", "Correlation", "Concordance", "Mean difference", "Limits"],
                    [[f"{p['a']} and {p['b']}", p["n"], f"{p['pearson']:.2f}", f"{p['concordance']:.2f}",
                      f"{p['limits']['bias']:.1f}", f"{p['limits']['lower']:.0f} to {p['limits']['upper']:.0f}"]
                     for p in groups["five readers"]["pairs"]]), "",
              "![Correlation is not agreement](fig_correlation_is_not_agreement.png)", ""]  # fmt: skip

    parts += ["## 3. Does the test keep its promise? (simulated)", "",
              "An algorithm with a true index of -5 points should pass in about 2.5% of studies.", "",
              table(["Readers in the world", "True index", "Readers", "Cases", "Passed, these readers only",
                     "Passed, other readers too", "Interval holds the truth, narrow", "Interval holds the truth, wide"],
                    [[r["world"], f"{100 * r['true_index']:.0f}", r["readers"], r["cases"], pct(r["passed_cases_only"], 1),
                      pct(r["passed_with_readers"], 1), pct(r["covered_cases_only"], 1),
                      pct(r["covered_with_readers"], 1)] for r in check["rows"]]), "",
              f"Each row: {check['rows'][0]['studies']} simulated studies.", "",
              "![False passes](fig_false_passes.png)", ""]  # fmt: skip
    parts += model_section(cats, count_check)
    (RESULTS / "summary.md").write_text("\n".join(parts))


if __name__ == "__main__":
    her2, tils, check = load("her2_gastric.json"), load("tils.json"), load("interval_check.json")
    camps_figure(her2)
    seat_figure(her2)
    correlation_figure()
    promise_figure(check)
    cats, count_check = load("cat_lymphocytes.json"), load("count_interval_check.json")
    model_figure(cats)
    summary(her2, tils, check, cats, count_check)
