"""Agreement for categories: percent agreement, kappas and AC1."""

import numpy as np
from scipy.special import comb
from scipy.stats import norm


def weight_matrix(k: int, kind: str = "none") -> np.ndarray:
    """Credit for each pair of categories: 1 on the diagonal, less for near misses."""
    gap = np.abs(np.subtract.outer(np.arange(k), np.arange(k)))
    if kind == "none":
        return (gap == 0).astype(float)
    if kind == "linear":
        return 1 - gap / (k - 1)
    if kind == "quadratic":
        return 1 - gap**2 / (k - 1) ** 2
    raise ValueError("weights are none, linear or quadratic")


def wilson(successes: float, n: float, level: float = 0.95) -> list[float]:
    """Interval for a proportion that behaves near 0% and 100%."""
    if n == 0:
        return [float("nan"), float("nan")]
    z = norm.ppf((1 + level) / 2)
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z / (1 + z * z / n) * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [float(max(0, centre - half)), float(min(1, centre + half))]


def cross_table(a, b, values) -> np.ndarray:
    a, b = np.asarray(a, float), np.asarray(b, float)
    keep = ~(np.isnan(a) | np.isnan(b))
    table = np.zeros((len(values), len(values)))
    np.add.at(table, (np.searchsorted(values, a[keep]), np.searchsorted(values, b[keep])), 1)
    return table


def kappa_from_counts(counts, weights):
    """Cohen's kappa for one or many tables. The last two axes are the table."""
    counts = np.asarray(counts, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        p = counts / counts.sum((-1, -2), keepdims=True)
    observed = (p * weights).sum((-1, -2))
    expected = (p.sum(-1)[..., :, None] * p.sum(-2)[..., None, :] * weights).sum((-1, -2))
    with np.errstate(divide="ignore", invalid="ignore"):
        # Both raters used one and the same category throughout: kappa has no meaning.
        return np.where(expected >= 1 - 1e-12, np.nan, (observed - expected) / (1 - expected))


def cohen_kappa(table, weights: str = "none", level: float = 0.95) -> dict:
    """Two raters, with the large-sample interval of Fleiss, Cohen and Everitt (1969)."""
    table = np.asarray(table, float)
    w = weight_matrix(len(table), weights)
    n = table.sum()
    p = table / n
    row, col = p.sum(1), p.sum(0)
    observed = float((p * w).sum())
    expected = float((np.outer(row, col) * w).sum())
    if expected >= 1 - 1e-12:
        nan = float("nan")
        return dict(kappa=nan, ci=[nan, nan], observed=observed, expected=expected, n=int(n))
    kappa = (observed - expected) / (1 - expected)
    pull = (w @ col)[:, None] + (row @ w)[None, :]
    spread = (p * (w - pull * (1 - kappa)) ** 2).sum() - (kappa - expected * (1 - kappa)) ** 2
    se = np.sqrt(max(spread, 0) / n) / (1 - expected)
    z = norm.ppf((1 + level) / 2)
    ci = [float(max(-1, kappa - z * se)), float(min(1, kappa + z * se))]
    return dict(
        kappa=float(kappa), se=float(se), ci=ci, observed=observed, expected=expected, n=int(n)
    )


def counts_per_case(ratings, values) -> np.ndarray:
    """How many readers put each case in each category (cases x categories)."""
    return (np.asarray(ratings)[:, :, None] == np.asarray(values)).sum(1).astype(float)


def multi_reader_sums(counts) -> np.ndarray:
    """Per case: a flag, the share of reader pairs that agree, and the share of votes per category.

    Cases with fewer than two votes say nothing about agreement and count as zero.
    """
    votes = counts.sum(1)
    usable = votes >= 2
    safe = np.where(usable, votes, 2)
    pairs = (counts * (counts - 1)).sum(1) / (safe * (safe - 1))
    share = counts / safe[:, None]
    return np.column_stack([usable, pairs * usable, share * usable[:, None]])


def percent_agreement(sums):
    return sums[..., 1] / sums[..., 0]


def fleiss_kappa(sums):
    p = sums[..., 2:] / sums[..., :1]
    expected = (p**2).sum(-1)
    observed = percent_agreement(sums)
    return np.where(expected >= 1 - 1e-12, np.nan, (observed - expected) / (1 - expected))


def gwet_ac1(sums):
    p = sums[..., 2:] / sums[..., :1]
    expected = (p * (1 - p)).sum(-1) / (p.shape[-1] - 1)
    return (percent_agreement(sums) - expected) / (1 - expected)


def specific_sums(positive) -> np.ndarray:
    """Sums for positive and negative agreement. `positive` is 1, 0 or NaN, cases x readers."""
    yes = np.nansum(positive, axis=1)
    votes = (~np.isnan(positive)).sum(1)
    no = votes - yes
    others = votes - 1
    usable = votes >= 2
    return np.column_stack([yes * (yes - 1), yes * others, no * (no - 1), no * others]) * (
        usable[:, None]
    )


def positive_agreement(sums):
    """When one reader says positive, how often does another reader say it too?"""
    return sums[..., 0] / sums[..., 1]


def negative_agreement(sums):
    return sums[..., 2] / sums[..., 3]


def pair_tables(ratings, values) -> tuple[np.ndarray, list[tuple[int, int]]]:
    """Per case, the cross table cell of every reader pair (cases x pairs x k x k)."""
    ratings = np.asarray(ratings, float)
    k, readers = len(values), ratings.shape[1]
    one = (ratings[:, :, None] == np.asarray(values)).astype(float)
    pairs = [(a, b) for a in range(readers) for b in range(a + 1, readers)]
    first, second = [p[0] for p in pairs], [p[1] for p in pairs]
    cells = one[:, first, :, None] * one[:, second, None, :]
    return cells.reshape(len(ratings), len(pairs), k, k), pairs


def unanimity_curve(counts) -> list[float]:
    """Chance that m randomly chosen readers all agree, for m = 2, 3, ... (complete cases only)."""
    readers = int(counts.sum(1).max())
    full = counts[counts.sum(1) == readers]
    return [
        float((comb(full, m).sum(1) / comb(readers, m)).mean()) for m in range(2, readers + 1)
    ]
