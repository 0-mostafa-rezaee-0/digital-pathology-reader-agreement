"""Run the package on the real ratings and write results/*.json and the figures.

    python scripts/analyze_real_data.py
"""

import itertools
import json
from pathlib import Path

import numpy as np

from reader_agreement import analyze, every_reader_as_candidate, read_csv
from reader_agreement import categorical as cat
from reader_agreement import continuous as con
from reader_agreement import planner as plan
from reader_agreement.cli import clean
from reader_agreement.one_more_reader import planning_values
from reader_agreement.resample import Resampler

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES, RESULTS = ROOT / "web" / "examples", ROOT / "results"


def save(name, data):
    (RESULTS / name).write_text(json.dumps(clean(data), indent=1) + "\n")


def pair_agreement(x, columns_a, columns_b):
    """Mean agreement over all pairs with one reader from each group."""
    pairs = {tuple(sorted(p)) for p in itertools.product(columns_a, columns_b) if p[0] != p[1]}
    return float(np.mean([(x[:, a] == x[:, b]).mean() for a, b in pairs]))


def split_at_largest_gap(shares):
    order = np.argsort(shares)
    gaps = np.diff(np.asarray(shares)[order])
    cut = int(gaps.argmax()) + 1
    return sorted(int(i) for i in order[:cut]), sorted(int(i) for i in order[cut:])


def her2():
    table = read_csv(EXAMPLES / "her2_gastric.csv")
    r = table.ratings
    full = analyze(table)
    cutoffs = {f"{c}+ or more": analyze(table, cutoff=float(c))["cutoff"] for c in (1, 2, 3)}
    positive = r >= 2
    few, many = split_at_largest_gap(positive.mean(0))
    groups = dict(
        rule="readers split at the largest gap in their share of 2+ or more",
        few_positives=[table.readers[i] for i in few],
        many_positives=[table.readers[i] for i in many],
        share_few=[float(positive[:, i].mean()) for i in few],
        share_many=[float(positive[:, i].mean()) for i in many],
        agreement_within_few=pair_agreement(positive, few, few),
        agreement_within_many=pair_agreement(positive, many, many),
        agreement_across=pair_agreement(positive, few, many),
    )
    seats = {}
    for name, options in {
        "exact": dict(kind="exact"),
        "2+ or more": dict(kind="cutoff", cutoff=2.0),
        "3+": dict(kind="cutoff", cutoff=3.0),
    }.items():
        seats[name] = [
            dict(reader=n, **x)
            for n, x in zip(table.readers, every_reader_as_candidate(r, **options), strict=True)
        ]
    one_reference = []
    for j, name in enumerate(table.readers):
        others = [i for i in range(len(table.readers)) if i != j]
        kappas = [
            cat.cohen_kappa(cat.cross_table(r[:, j], r[:, i], [0, 1, 2, 3]), "quadratic")["kappa"]
            for i in others
        ]
        same = [float((positive[:, j] == positive[:, i]).mean()) for i in others]
        one_reference.append(
            dict(reader=name, weighted_kappa=[min(kappas), max(kappas)],
                 agreement_2_or_more=[min(same), max(same)])
        )  # fmt: skip
    save(
        "her2_gastric.json",
        dict(full=full, cutoffs=cutoffs, groups=groups, readers_in_the_seat=seats,
             against_one_reference=one_reference, small_panels=small_panels(r, table.readers),
             plan=sample_size(r)),
    )  # fmt: skip


def small_panels(ratings, names, size=3, cutoff=2.0, margin=0.05):
    """Each real reader as the candidate, tested against every possible panel of three others."""
    positive = (ratings >= cutoff).astype(float)
    same = np.array([[np.mean(a == b) for a in positive.T] for b in positive.T])
    rows = []
    for j, name in enumerate(names):
        others = [i for i in range(len(names)) if i != j]
        index = np.array(
            [
                np.mean([same[j, i] for i in panel])
                - np.mean([same[a, b] for a, b in itertools.combinations(panel, 2)])
                for panel in itertools.combinations(others, size)
            ]
        )
        rows.append(
            dict(reader=name, panels=len(index), lowest=index.min(), highest=index.max(),
                 share_above_minus_margin=float((index > -margin).mean()))
        )  # fmt: skip
    return dict(size=size, cutoff=cutoff, margin=margin, rows=rows)


def sample_size(ratings, cutoff=2.0, margin=0.05, draws=100):
    """Could a study with k of these pathologists ever settle the margin at 2+ or more?

    Each draw picks a candidate and a panel at random and asks the planner how many cases would give
    80% power if the candidate's true index were zero.
    """
    rng = np.random.default_rng(20)
    readers = ratings.shape[1]
    sampler = Resampler(np.arange(len(ratings)), 200, 1)
    rows = []
    for k in (3, 5, 8, 11, 14):
        answers, margins = [], []
        for _ in range(draws):
            chosen = rng.permutation(readers)[: k + 1]
            found = planning_values(ratings[:, chosen[1:]], ratings[:, chosen[0]], "cutoff", cutoff, sampler)
            answers.append(
                plan.cases_for_one_more_reader(found["sd_per_case"], margin, se_readers=found["se_readers"])
            )
            margins.append((1.96 + 0.8416) * found["se_readers"])
        finite = [a for a in answers if a is not None]
        rows.append(
            dict(readers=k, draws=draws, possible=len(finite) / draws,
                 median_cases_when_possible=float(np.median(finite)) if finite else None,
                 median_smallest_margin=float(np.median(margins)))
        )  # fmt: skip
    return dict(cutoff=cutoff, margin=margin, power=0.8, rows=rows)


def same_regions(five, six):
    """The five readers and the six experts, first apart and then on the regions they share."""

    def describe(ratings):
        full = ratings[~np.isnan(ratings).any(1)]
        sums = con.anova_sums(full).sum(0)
        first, second = np.triu_indices(ratings.shape[1], 1)
        gaps = np.abs(ratings[:, first] - ratings[:, second])
        gaps = gaps[~np.isnan(gaps)]
        return dict(
            regions_scored_by_all=len(full),
            icc21=con.icc_values(sums)["ICC(2,1)"],
            spread=float(np.sqrt(con.variance_parts(sums)["cases"])),
            gap_limit=float(con.reader_gap(sums)),
            mean_gap=float(gaps.mean()),
            share_of_gaps_inside_limit=float((gaps < con.reader_gap(sums)).mean()),
        )

    where = {c: i for i, c in enumerate(five.cases)}
    there = [where[c] for c in six.cases]  # every expert region is also in the first table
    a, b = five.ratings[there], six.ratings
    both = ~np.isnan(a).any(1) & ~np.isnan(b).any(1)
    return {
        "five readers, all their regions": describe(five.ratings),
        "five readers, the experts' regions": describe(a),
        "six experts, all their regions": describe(b),
        "five readers, regions scored by all eleven": describe(a[both]),
        "six experts, regions scored by all eleven": describe(b[both]),
    }


def region_bootstrap(table):
    """ICC(3,1) with regions drawn one by one, and with whole slides."""
    complete = ~np.isnan(table.ratings).any(1)
    sums = con.anova_sums(table.ratings[complete])
    slides = np.unique(table.clusters[complete], return_inverse=True)[1]
    return {
        name: Resampler(groups, 4000, 1).interval(sums, lambda s: con.icc_values(s)["ICC(3,1)"])
        for name, groups in (("regions", np.arange(len(sums))), ("slides", slides))
    }


def tils():
    tables = {
        "five readers": read_csv(EXAMPLES / "til_readers.csv"),
        "six experts": read_csv(EXAMPLES / "til_experts.csv"),
    }
    out = {}
    for name, table in tables.items():
        pairs = []
        for a, b in itertools.combinations(range(table.n_readers), 2):
            x, y = table.ratings[:, a], table.ratings[:, b]
            sums = con.two_way_sums(x, y).sum(0)
            pairs.append(
                dict(a=table.readers[a], b=table.readers[b], n=int(sums[0]),
                     pearson=con.pearson(sums), concordance=con.concordance(sums),
                     limits=con.bland_altman(x, y))
            )  # fmt: skip
        out[name] = dict(
            report=analyze(table),
            pairs=pairs,
            cutoffs={
                "more than 10%": analyze(table, cutoff=11.0)["cutoff"],
                "more than 40%": analyze(table, cutoff=41.0)["cutoff"],
            },
        )
    comparison = same_regions(*tables.values())
    save("tils.json", dict(groups=out, same_regions=comparison, resampling=region_bootstrap(tables["five readers"])))


if __name__ == "__main__":
    RESULTS.mkdir(exist_ok=True)
    her2()
    tils()
