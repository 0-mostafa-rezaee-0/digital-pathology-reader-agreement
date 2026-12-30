"""One call that turns a table into every statistic the project offers."""

import numpy as np

from . import categorical as cat
from . import continuous as con
from .one_more_reader import every_reader_as_candidate, planning_values, try_one_more_reader
from .resample import Resampler
from .table import Table

MAX_CATEGORIES = 12


def guess_kind(table: Table) -> str:
    """Few whole-number steps look like categories. Anything else is a measurement."""
    values = table.values
    whole = np.allclose(values, np.round(values))
    return "categories" if table.labels or (whole and len(values) <= 7) else "numbers"


def scale(table: Table) -> np.ndarray:
    """The categories. For whole numbers, steps that nobody used are kept: 0, 1, 3 means 0 to 3."""
    if table.labels:
        return np.arange(len(table.labels), dtype=float)
    values = table.values
    if np.allclose(values, np.round(values)) and values[-1] - values[0] < MAX_CATEGORIES:
        return np.arange(values[0], values[-1] + 1)
    return values


def _with_ci(sampler, sums, statistic) -> dict:
    with np.errstate(divide="ignore", invalid="ignore"):
        value = float(statistic(sums.sum(0)))
    return dict(value=value, ci=sampler.interval(sums, statistic))


def category_section(ratings, values, sampler) -> dict:
    """Agreement among readers on the full scale."""
    counts = cat.counts_per_case(ratings, values)
    sums = cat.multi_reader_sums(counts)
    tables, pairs = cat.pair_tables(ratings, values)
    k = len(values)
    flat = tables.reshape(len(ratings), -1)

    def mean_pair_kappa(kind):
        w = cat.weight_matrix(k, kind)

        def statistic(total):
            shaped = total.reshape(*total.shape[:-1], len(pairs), k, k)
            with np.errstate(invalid="ignore"):
                each = cat.kappa_from_counts(shaped, w)
            return np.nanmean(each, axis=-1)

        return statistic

    each = cat.kappa_from_counts(tables.sum(0), cat.weight_matrix(k, "quadratic"))
    votes = counts.sum(1)
    full = counts[votes == ratings.shape[1]]
    return dict(
        percent_agreement=_with_ci(sampler, sums, cat.percent_agreement),
        fleiss_kappa=_with_ci(sampler, sums, cat.fleiss_kappa),
        gwet_ac1=_with_ci(sampler, sums, cat.gwet_ac1),
        mean_pairwise_kappa=_with_ci(sampler, flat, mean_pair_kappa("none")),
        mean_pairwise_weighted_kappa=_with_ci(sampler, flat, mean_pair_kappa("quadratic")),
        pairwise_weighted_kappa=[
            dict(pair=list(p), kappa=float(v)) for p, v in zip(pairs, each, strict=True)
        ],
        all_agree=float((full.max(1) == ratings.shape[1]).mean()) if len(full) else None,
        unanimity_curve=cat.unanimity_curve(counts) if len(full) else [],
        category_share=[
            [float(v) for v in (ratings == c).sum(0) / (~np.isnan(ratings)).sum(0)] for c in values
        ],
    )


def cutoff_section(ratings, cutoff, sampler) -> dict:
    """The same readers when only one question matters: at or above the cut-off?"""
    positive = np.where(np.isnan(ratings), np.nan, (ratings >= cutoff).astype(float))
    sums = cat.multi_reader_sums(cat.counts_per_case(positive, [0, 1]))
    specific = cat.specific_sums(positive)
    return dict(
        cutoff=cutoff,
        positive_share=float(np.nanmean(positive)),
        positive_share_per_reader=[float(v) for v in np.nanmean(positive, axis=0)],
        percent_agreement=_with_ci(sampler, sums, cat.percent_agreement),
        fleiss_kappa=_with_ci(sampler, sums, cat.fleiss_kappa),
        gwet_ac1=_with_ci(sampler, sums, cat.gwet_ac1),
        positive_agreement=_with_ci(sampler, specific, cat.positive_agreement),
        negative_agreement=_with_ci(sampler, specific, cat.negative_agreement),
    )


def number_section(ratings, clusters, reps, seed, level) -> dict | None:
    """ICC and the gap between readers, on cases that every reader scored."""
    complete = ~np.isnan(ratings).any(1)
    if complete.sum() < 3:
        return None
    full, groups = ratings[complete], np.unique(clusters[complete], return_inverse=True)[1]
    sums = con.anova_sums(full)
    clustered = groups.max() + 1 < len(full)
    sampler = Resampler(groups, reps, seed, level)
    forms = con.icc(full, level)
    for name, entry in forms.items():
        entry["ci_resampled"] = sampler.interval(sums, lambda s, n=name: con.icc_values(s)[n])
    return dict(
        n=int(complete.sum()),
        clustered=bool(clustered),
        icc=forms,
        reader_gap=_with_ci(sampler, sums, con.reader_gap),
        variance={k: float(v) for k, v in con.variance_parts(sums.sum(0)).items()},
        reader_means=[float(v) for v in full.mean(0)],
    )


def algorithm_section(table, kind, values, sampler) -> list[dict]:
    """The algorithm against each reader alone. The spread is the point, not any single row."""
    rows = []
    for j, name in enumerate(table.readers):
        a, b = table.algorithm, table.ratings[:, j]
        sums = con.two_way_sums(a, b)
        row = dict(reader=name, n=int(sums[:, 0].sum()))
        if row["n"] < 3:
            rows.append(row)
            continue
        row["pearson"] = _with_ci(sampler, sums, con.pearson)
        row["concordance"] = _with_ci(sampler, sums, con.concordance)
        row["limits"] = con.bland_altman(a, b)
        if kind == "categories":
            counts = cat.cross_table(a, b, values)
            row["agreement"] = dict(
                value=float(np.trace(counts) / counts.sum()),
                ci=cat.wilson(np.trace(counts), counts.sum()),
            )
            row["weighted_kappa"] = cat.cohen_kappa(counts, "quadratic")
        rows.append(row)
    return rows


def analyze(
    table: Table,
    kind: str | None = None,
    cutoff: float | None = None,
    margin: float | None = None,
    reps: int = 2000,
    seed: int = 1,
    level: float = 0.95,
) -> dict:
    """Everything. `cutoff` is a value of the score; positive means at or above it."""
    kind = kind or guess_kind(table)
    ratings, values = table.ratings, table.values
    if kind == "numbers" and table.labels:
        raise ValueError("Some scores are words, so they cannot be treated as numbers.")
    if kind == "categories" and len(values) > MAX_CATEGORIES:
        raise ValueError(f"{len(values)} categories are too many. Treat the scores as numbers.")
    if len(values) < 2:
        raise ValueError("Every score is the same, so agreement cannot be studied.")
    if table.n_clusters < 2:
        raise ValueError("All cases belong to one slide or patient, so no interval can be computed.")
    if kind == "categories":
        values = scale(table)
    sampler = Resampler(table.clusters, reps, seed, level)
    out = dict(
        kind=kind,
        n_cases=table.n_cases,
        n_clusters=table.n_clusters,
        n_readers=table.n_readers,
        readers=table.readers,
        labels=table.labels or [f"{v:g}" for v in values],
        missing=int(np.isnan(ratings).sum()),
        numbers=number_section(ratings, table.clusters, reps, seed, level),
    )
    if kind == "categories":
        out["categories"] = category_section(ratings, values, sampler)
    if cutoff is not None:
        out["cutoff"] = cutoff_section(ratings, cutoff, sampler)
    agreement = "cutoff" if cutoff is not None else "exact" if kind == "categories" else "gap"
    if margin is None:
        # For numbers there is no universal margin; a tenth of the readers' own spread is a start.
        margin = 0.05 if agreement != "gap" else float(0.1 * np.nanstd(ratings))
    options = dict(kind=agreement, cutoff=cutoff, margin=margin, resampler=sampler)
    if table.n_readers >= 3:
        out["readers_as_candidates"] = every_reader_as_candidate(ratings, **options)
    if table.algorithm is not None:
        seat = try_one_more_reader(ratings, table.algorithm, **options)
        if seat["ci_readers"] is not None:
            seat["planning"] = planning_values(ratings, table.algorithm, agreement, cutoff, sampler)
        out["one_more_reader"] = seat
        out["algorithm_vs_each_reader"] = algorithm_section(table, kind, values, sampler)
    return out
