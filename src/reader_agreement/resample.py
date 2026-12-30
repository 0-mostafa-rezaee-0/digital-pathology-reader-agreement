"""Confidence intervals by drawing whole cases (or whole slides) again and again.

Every statistic here can be written as a function of sums over cases. So each cluster gives one row
of sums, a resample adds up the rows it drew, and the statistic is computed from the total. That
keeps thousands of resamples fast, and it keeps regions of one slide together.
"""

import numpy as np

from .rng import uniform


def draw_counts(n_clusters: int, reps: int, seed: int) -> np.ndarray:
    """How often each cluster is drawn in each resample (reps x clusters)."""
    picks = np.floor(uniform(seed, reps * n_clusters) * n_clusters).astype(int)
    rows = np.repeat(np.arange(reps), n_clusters)
    flat = np.bincount(rows * n_clusters + picks, minlength=reps * n_clusters)
    return flat.reshape(reps, n_clusters).astype(float)


def by_cluster(per_case: np.ndarray, clusters: np.ndarray, n_clusters: int) -> np.ndarray:
    """Add up the rows of a cases x columns array inside each cluster."""
    per_case = np.asarray(per_case, float)
    if per_case.ndim == 1:
        per_case = per_case[:, None]
    total = np.zeros((n_clusters, per_case.shape[1]))
    np.add.at(total, clusters, per_case)
    return total


class Resampler:
    """Holds one set of draws, so that all statistics of a table share the same resamples."""

    def __init__(self, clusters, reps: int = 2000, seed: int = 1, level: float = 0.95):
        self.clusters = np.asarray(clusters)
        self.n_clusters = int(self.clusters.max()) + 1
        self.level = level
        self.counts = draw_counts(self.n_clusters, reps, seed)

    def replicate(self, per_case, statistic) -> np.ndarray:
        """`statistic` takes sums (..., columns) and works on the last axis."""
        with np.errstate(divide="ignore", invalid="ignore"):
            return statistic(self.counts @ by_cluster(per_case, self.clusters, self.n_clusters))

    def interval(self, per_case, statistic) -> list[float]:
        return percentile_interval(self.replicate(per_case, statistic), self.level)


def percentile_interval(values, level: float = 0.95) -> list[float]:
    values = values[np.isfinite(values)]
    if len(values) < 20:
        return [float("nan"), float("nan")]
    tail = (1 - level) / 2
    return [float(v) for v in np.quantile(values, [tail, 1 - tail])]
