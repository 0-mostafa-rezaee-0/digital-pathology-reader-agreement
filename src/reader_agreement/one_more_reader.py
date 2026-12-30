"""Does the algorithm behave like one more reader?

No reader is taken as the truth. The question is whether swapping a reader for the algorithm would
change how often two scores of the same case agree:

    index = (algorithm-to-reader agreement) - (reader-to-reader agreement)

Zero means that a pair with the algorithm in it agrees as often as two readers do. The idea is known
as interchangeability, or individual equivalence. Papers use both signs; here, higher is better.

"Agreement" can be the same category, the same side of a cut-off, or, for numbers, the absolute gap
with a minus sign, so that the index is in the units of the score.
"""

import numpy as np
from scipy.stats import t as t_dist

from .resample import Resampler

MIN_CLUSTERS = 10


def credit(x, y, kind: str, cutoff: float | None = None):
    """How well two scores agree, for whole arrays. NaN where either is missing."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if kind == "exact":
        same = (x == y).astype(float)
    elif kind == "cutoff":
        same = ((x >= cutoff) == (y >= cutoff)).astype(float)
    elif kind == "gap":
        same = -np.abs(x - y)
    else:
        raise ValueError("kind is exact, cutoff or gap")
    return np.where(np.isnan(x) | np.isnan(y), np.nan, same)


class PairCredit:
    """All credits of a table, stored once: algorithm with reader, and reader with reader."""

    def __init__(self, ratings, algorithm, kind, cutoff=None):
        ratings = np.asarray(ratings, float)
        algorithm = np.asarray(algorithm, float)
        self._store(
            credit(algorithm[:, None], ratings, kind, cutoff),
            credit(ratings[:, :, None], ratings[:, None, :], kind, cutoff),
        )

    def _store(self, with_algorithm, between):
        self.n_readers = with_algorithm.shape[1]
        self.with_algorithm, self.between = with_algorithm, between.copy()
        for j in range(self.n_readers):
            self.between[:, j, j] = np.nan

    @classmethod
    def from_credits(cls, credits, candidate: int):
        """From agreement that was worked out elsewhere, for example how many marked cells match.

        `credits` is cases x raters x raters. `candidate` sits in the algorithm's seat, and all the
        other raters are the panel.
        """
        credits = np.asarray(credits, float)
        others = [i for i in range(credits.shape[1]) if i != candidate]
        pairs = cls.__new__(cls)
        pairs._store(credits[:, candidate][:, others], credits[:, others][:, :, others])
        return pairs

    def sums(self, readers=None) -> np.ndarray:
        """Per case: a flag, mean credit with the algorithm, mean credit between readers.

        A case counts only if the algorithm and at least two readers scored it.
        """
        keep = np.arange(self.n_readers) if readers is None else np.asarray(readers)
        first = self.with_algorithm[:, keep]
        second = self.between[:, keep][:, :, keep].reshape(len(first), -1)
        n_first, n_second = (~np.isnan(first)).sum(1), (~np.isnan(second)).sum(1)
        usable = (n_first > 0) & (n_second > 0)
        mean_first = np.nansum(first, 1) / np.maximum(n_first, 1)
        mean_second = np.nansum(second, 1) / np.maximum(n_second, 1)
        return np.column_stack([usable, mean_first * usable, mean_second * usable])


def _index(sums):
    return (sums[..., 1] - sums[..., 2]) / sums[..., 0]


def one_more_reader(
    ratings,
    algorithm,
    kind: str = "exact",
    cutoff: float | None = None,
    margin: float = 0.05,
    clusters=None,
    reps: int = 2000,
    seed: int = 1,
    level: float = 0.95,
    resampler: Resampler | None = None,
) -> dict:
    """Index with two intervals.

    `ci_cases` treats these readers as the only ones that matter. `ci_readers` also allows for other
    readers having been asked: it adds a delete-one-reader jackknife variance to the case variance.
    The verdict uses the second, wider interval, so it needs at least three readers.
    """
    pairs = PairCredit(ratings, algorithm, kind, cutoff)
    return seat_test(pairs, kind, cutoff, margin, clusters, reps, seed, level, resampler)


def seat_test(
    pairs: PairCredit,
    kind: str,
    cutoff: float | None = None,
    margin: float = 0.05,
    clusters=None,
    reps: int = 2000,
    seed: int = 1,
    level: float = 0.95,
    resampler: Resampler | None = None,
) -> dict:
    """The test itself, for any kind of agreement between two raters. See `one_more_reader`."""
    if pairs.n_readers < 2:
        raise ValueError("At least two readers are needed.")
    if resampler is None:
        n = len(pairs.with_algorithm)
        clusters = np.arange(n) if clusters is None else np.asarray(clusters)
        resampler = Resampler(clusters, reps, seed, level)
    sums = pairs.sums()
    total = sums.sum(0)
    if total[0] < 2:
        raise ValueError("Too few cases were scored by the algorithm and by two readers.")
    n_clusters = len(np.unique(resampler.clusters[sums[:, 0] > 0]))
    index = float(_index(total))
    replicates = resampler.replicate(sums, _index)
    replicates = replicates[np.isfinite(replicates)]
    tail = (1 - level) / 2
    ci_cases = [float(v) for v in np.quantile(replicates, [tail, 1 - tail])]
    var_cases = float(replicates.var(ddof=1))

    k = pairs.n_readers
    result = dict(
        kind=kind,
        cutoff=cutoff,
        margin=margin,
        n=int(total[0]),
        n_clusters=n_clusters,
        n_readers=k,
        algorithm_reader=float(total[1] / total[0]),
        reader_reader=float(total[2] / total[0]),
        index=index,
        ci_cases=ci_cases,
        se_cases=float(np.sqrt(var_cases)),
        sd_per_case=_spread(sums),
    )
    if k >= 3:
        left_out = np.array(
            [_index(pairs.sums([i for i in range(k) if i != j]).sum(0)) for j in range(k)]
        )
        left_out = left_out[np.isfinite(left_out)]
        m = len(left_out)
        var_readers = float((m - 1) / m * ((left_out - left_out.mean()) ** 2).sum())
        se = np.sqrt(var_cases + var_readers)
        if var_cases + var_readers < 1e-20 or n_clusters < 2:
            df = 1.0
        else:
            share = var_cases / (var_cases + var_readers)
            df = float(1 / (share**2 / (n_clusters - 1) + (1 - share) ** 2 / (m - 1)))
        half = float(t_dist.ppf(1 - tail, df) * se)
        result.update(
            se_readers=float(np.sqrt(var_readers)), df=df, ci_readers=[index - half, index + half]
        )
    else:
        result.update(se_readers=None, df=None, ci_readers=None)
    result["verdict"] = verdict(result)
    return result


def _spread(sums) -> float:
    d = (sums[:, 1] - sums[:, 2])[sums[:, 0] > 0]
    return float(d.std(ddof=1)) if len(d) > 1 else float("nan")


def verdict(result) -> str:
    """Plain result of the test, from the wider interval, or the reason why there is none."""
    if result["index"] is None:
        return "too little overlap"
    if result["ci_readers"] is None:
        return "too few readers"
    if result["n_clusters"] < MIN_CLUSTERS:
        return "too few cases"
    if result["se_cases"] < 1e-10:
        return "no variation"
    low, high = result["ci_readers"]
    if low > -result["margin"]:
        return "within margin"
    if high < -result["margin"]:
        return "worse than margin"
    return "not settled"


def try_one_more_reader(ratings, algorithm, kind="exact", cutoff=None, margin=0.05, **options) -> dict:
    """The same test, but a candidate who shares too few cases with the others gets an empty row."""
    try:
        return one_more_reader(ratings, algorithm, kind, cutoff, margin, **options)
    except ValueError:
        return dict(
            kind=kind,
            cutoff=cutoff,
            margin=margin,
            index=None,
            ci_cases=None,
            ci_readers=None,
            verdict="too little overlap",
        )


def planning_values(ratings, algorithm, kind="exact", cutoff=None, resampler=None) -> dict:
    """Two numbers for the planner: the part that shrinks with more cases, and the part that does not.

    The jackknife over readers also picks up noise from the finite number of cases. Resampling the
    cases adds the same noise once more, so the growth shows how large it is, and it is moved to
    the part that shrinks.
    """
    ratings = np.asarray(ratings, float)
    k = ratings.shape[1]
    if resampler is None:
        resampler = Resampler(np.arange(len(ratings)))
    pairs = PairCredit(ratings, algorithm, kind, cutoff)
    sums = pairs.sums()
    without = [pairs.sums([i for i in range(k) if i != j]) for j in range(k)]

    def jackknife(total):
        left_out = np.stack([_index(total[..., 3 * j : 3 * j + 3]) for j in range(k)], axis=-1)
        return (k - 1) * left_out.var(axis=-1)

    rows = np.concatenate(without, axis=1)
    seen = float(jackknife(rows.sum(0)))
    noise = min(seen, max(0.0, float(np.nanmean(resampler.replicate(rows, jackknife))) - seen))
    return dict(
        sd_per_case=float(np.sqrt(_spread(sums) ** 2 + noise * sums[:, 0].sum())),
        se_readers=float(np.sqrt(seen - noise)),
    )


def every_reader_as_candidate(ratings, kind="exact", cutoff=None, margin=0.05, **options) -> list:
    """Put each human in the algorithm's seat and test them against the other readers.

    This shows how strict the test is. If good readers fail it, an algorithm may fail it too.
    """
    ratings = np.asarray(ratings, float)
    k = ratings.shape[1]
    if k < 3:
        raise ValueError("This needs at least three readers.")
    return [
        try_one_more_reader(
            np.delete(ratings, j, axis=1), ratings[:, j], kind, cutoff, margin, **options
        )
        for j in range(k)
    ]
