"""Put a real algorithm in the seat: a model that finds lymphocytes, next to 11 pathologists.

    python scripts/analyze_algorithm.py

The slides are intestinal biopsies of cats. Three questions, from easy to hard:

1. Counts. In one small region per slide, does the model count as many cells as one more pathologist
   would? The margin is the tool's default, a tenth of the spread of the pathologists' counts.
2. Same cells. Do the model's marks sit on the same cells? Two marks match if they are at most 3.5
   micrometers apart, the radius of the circle that the pathologists drew. 5 and 7 are tried as well.
   The margin is 5 points of F1.
3. Grades. The pathologists graded whole slides from 0, normal, to 3, marked. The model gives a density.
   It is cut into four grades so that they are as common as the pathologists' grades. The cuts for a
   slide come from the other slides. The question is "moderate or marked?", with a margin of 5 points.

These rules were written down before the test was run. The totals per rater had been seen by then.

Four things changed after an independent review of the first results. The cut-offs for the grades come from
all other slides, not from nine tenths of them. And three checks were added: a cell of the epithelium may
find its partner in either layer, regions where two raters marked nothing count as agreement, and each
pathologist is compared with the majority of the other ten, the way the authors judged the model.
"""

import csv
from pathlib import Path

import numpy as np
from analyze_real_data import save

from reader_agreement import analyze, read_csv
from reader_agreement import categorical as cat
from reader_agreement import continuous as con
from reader_agreement.marks import f1, f1_table, majority, matched
from reader_agreement.one_more_reader import PairCredit, credit, seat_test
from reader_agreement.resample import Resampler

ROOT = Path(__file__).resolve().parents[1]
PLACES = {"epithelium": "cat_epithelium.csv", "lamina propria": "cat_lamina_propria.csv"}
READERS = [f"p{i:02d}" for i in range(1, 12)]
RATERS = [*READERS, "algorithm"]
LIMITS = (3.5, 5.0, 7.0)


def rows(name):
    with open(ROOT / "data" / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def every_seat(credits, kind, margin, sampler, cutoff=None):
    """The algorithm against all readers, then each reader against the other readers."""
    k = len(READERS)
    out = [dict(rater="algorithm", **seat_test(PairCredit.from_credits(credits, k), kind, cutoff, margin,
                                               resampler=sampler))]  # fmt: skip
    people = credits[:, :k, :k]
    for j, name in enumerate(READERS):
        pairs = PairCredit.from_credits(people, j)
        out.append(dict(rater=name, **seat_test(pairs, kind, cutoff, margin, resampler=sampler)))
    return out


def table_credits(scores, kind, cutoff=None):
    return credit(scores[:, :, None], scores[:, None, :], kind, cutoff)


def counts(place):
    table = read_csv(ROOT / "web" / "examples" / PLACES[place])
    report = analyze(table)
    margin = report["one_more_reader"]["margin"]
    everyone = np.column_stack([table.ratings, table.algorithm])
    sampler = Resampler(table.clusters)
    pearson = [con.pearson(con.two_way_sums(table.algorithm, r).sum(0)) for r in table.ratings.T]
    middle = np.median(table.ratings, axis=1)
    return dict(
        margin=margin,
        report=report,
        seats=every_seat(table_credits(everyone, "gap"), "gap", margin, sampler),
        mean_count={n: float(v) for n, v in zip(RATERS, everyone.mean(0), strict=True)},
        correlation_with_a_reader=[min(pearson), max(pearson)],
        correlation_with_median=con.pearson(con.two_way_sums(table.algorithm, middle).sum(0)),
        limits_with_median=con.bland_altman(table.algorithm, middle),
        algorithm_above_median=float((table.algorithm > middle).mean()),
        algorithm_below_median=float((table.algorithm < middle).mean()),
    )


def same_cells(marks, place, margin=0.05):
    slides = sorted({m["slide"] for m in marks})
    found = {(s, r): [] for s in slides for r in RATERS}
    for m in marks:
        if place in (m["place"], "either"):
            found[m["slide"], m["rater"]].append((float(m["x_um"]), float(m["y_um"])))
    cases = [[found[s, r] for r in RATERS] for s in slides]
    sampler = Resampler(np.arange(len(slides)))
    out = dict(margin=margin, limits={})
    for limit in LIMITS:
        out["limits"][f"{limit:g}"] = every_seat(f1_table(cases, limit), "f1", margin, sampler)
    return out


def by_region(marks):
    """slide -> rater -> list of (x, y, place)"""
    out = {s: {r: [] for r in RATERS} for s in sorted({m["slide"] for m in marks})}
    for m in marks:
        out[m["slide"]][m["rater"]].append((float(m["x_um"]), float(m["y_um"]), m["place"]))
    return out


def partner_in_either_layer(marks, place, limit=3.5, margin=0.05):
    """Marks of one layer, whose partner may carry the label of the other layer.

    Half the score comes from the first rater's marks in this layer and half from the second's.
    """
    regions = by_region(marks)
    credits = np.full((len(regions), 12, 12), np.nan)
    for i, region in enumerate(regions.values()):
        everything = [[m[:2] for m in region[r]] for r in RATERS]
        here = [[m[:2] for m in region[r] if m[2] == place] for r in RATERS]
        for a in range(12):
            for b in range(a + 1, 12):
                total = len(here[a]) + len(here[b])
                if total:
                    hits = matched(here[a], everything[b], limit) + matched(here[b], everything[a], limit)
                    credits[i, a, b] = credits[i, b, a] = hits / total
    return every_seat(credits, "f1", margin, Resampler(np.arange(len(regions))))


def without_the_outsiders(marks, place, limit=3.5, margin=0.05, drop=2):
    """The model again, after the pathologists who fit the others least are taken off the panel."""
    regions = by_region(marks)
    cases = [[[m[:2] for m in region[r] if m[2] == place] for r in RATERS] for region in regions.values()]
    credits = f1_table(cases, limit)
    sampler = Resampler(np.arange(len(regions)))
    seats = every_seat(credits, "f1", margin, sampler)[1:]
    gone = {s["rater"] for s in sorted(seats, key=lambda s: s["index"])[:drop]}
    keep = [i for i, r in enumerate(RATERS) if r not in gone]
    small = PairCredit.from_credits(credits[:, keep][:, :, keep], len(keep) - 1)
    return dict(left_out=sorted(gone), **seat_test(small, "f1", None, margin, resampler=sampler))


def empty_counts_as_agreement(marks, place, limit=3.5, margin=0.05):
    regions = by_region(marks)
    cases = [[[m[:2] for m in region[r] if m[2] == place] for r in RATERS] for region in regions.values()]
    credits = np.nan_to_num(f1_table(cases, limit), nan=1.0)
    return every_seat(credits, "f1", margin, Resampler(np.arange(len(regions))))[0]


def against_majority(marks, limit=3.5):
    """Typical F1 against a majority. A pathologist never helps to form the majority they are judged by."""
    regions = by_region(marks).values()

    def typical(rater, panel):
        out = {}
        reference = [majority([region[r] for r in panel]) for region in regions]
        for place in PLACES:
            each = []
            for region, ref in zip(regions, reference, strict=True):
                own = [m[:2] for m in region[rater] if m[2] == place]
                right = [m[:2] for m in ref if m[2] == place]
                if own or right:  # nothing on both sides says nothing about marks
                    each.append(f1(own, right, limit))
            out[place] = float(np.median(each))
        return out

    model = typical("algorithm", READERS)
    people, same_panels = [], []
    for name in READERS:
        rest = [r for r in READERS if r != name]
        people.append(typical(name, rest))
        same_panels.append(typical("algorithm", rest))
    return {
        place: dict(
            model_against_all_eleven=model[place],
            model_against_ten=float(np.mean([m[place] for m in same_panels])),
            pathologists_against_other_ten=[p[place] for p in people],
            mean_pathologist=float(np.mean([p[place] for p in people])),
        )
        for place in PLACES
    }


def cut_like_readers(density, grades):
    """Turn a density into grades 0 to 3 that are as common as the readers' own grades.

    The cut-offs for a slide come from all the other slides, so a slide never sets its own.
    """
    out = np.zeros(len(density))
    for i in range(len(density)):
        rest = np.arange(len(density)) != i
        shares = [(grades[rest] < g).mean() for g in (1, 2, 3)]
        out[i] = np.searchsorted(np.quantile(density[rest], shares), density[i], side="right")
    return out


def slide_grades(table, place, margin=0.05):
    chosen = [r for r in table if r["place"] == place]
    grades = np.array([[int(r[p]) for p in READERS] for r in chosen], float)
    density = np.array([float(r["cells_per_1000um2"]) for r in chosen])
    model = cut_like_readers(density, grades)
    everyone = np.column_stack([grades, model])
    sampler = Resampler(np.arange(len(chosen)))
    kappa = np.full((12, 12), np.nan)
    for a in range(12):
        for b in range(12):
            if a != b:
                kappa[a, b] = cat.cohen_kappa(
                    cat.cross_table(everyone[:, a], everyone[:, b], [0, 1, 2, 3]), "linear"
                )["kappa"]
    people = kappa[:11, :11][np.triu_indices(11, 1)]
    return dict(
        margin=margin,
        moderate_or_marked={n: float(v) for n, v in zip(RATERS, (everyone >= 2).mean(0), strict=True)},
        seats=every_seat(table_credits(everyone, "cutoff", 2.0), "cutoff", margin, sampler, 2.0),
        seats_exact=every_seat(table_credits(everyone, "exact"), "exact", margin, sampler),
        linear_kappa_between_readers=[float(people.min()), float(people.mean()), float(people.max())],
        linear_kappa_algorithm=[float(np.nanmin(kappa[11])), float(np.nanmean(kappa[11])), float(np.nanmax(kappa[11]))],
        all_readers_agree=int((grades.max(1) == grades.min(1)).sum()),
        slides=len(chosen),
    )


def main():
    marks, grades = rows("cat_marks.csv"), rows("cat_grades.csv")
    save(
        "cat_lymphocytes.json",
        dict(
            counts={p: counts(p) for p in PLACES},
            same_cells={p: same_cells(marks, p) for p in (*PLACES, "either")},
            partner_in_either_layer={p: partner_in_either_layer(marks, p) for p in PLACES},
            empty_counts_as_agreement={p: empty_counts_as_agreement(marks, p) for p in PLACES},
            without_the_outsiders={p: without_the_outsiders(marks, p) for p in PLACES},
            against_majority=against_majority(marks),
            grades={p: slide_grades(grades, p) for p in PLACES},
        ),
    )


if __name__ == "__main__":
    main()
