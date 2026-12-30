"""How many cases? Each function answers for one kind of study."""

import numpy as np
from scipy.stats import norm

from .categorical import weight_matrix, wilson


def _z(level):
    return norm.ppf((1 + level) / 2)


def cases_for_proportion(p: float, half_width: float, level: float = 0.95) -> int:
    """Smallest n for which half of the Wilson interval's width is at most `half_width`."""
    if not 0 <= p <= 1 or not 0 < half_width < 0.5:
        raise ValueError("p lies in 0 to 1 and the half width in 0 to 0.5")

    def fits(n):
        low, high = wilson(p * n, n, level)
        return (high - low) / 2 <= half_width

    return _smallest(fits)


def _smallest(fits, start: int = 2) -> int:
    high = start
    while not fits(high):
        high *= 2
        if high > 10**8:
            raise ValueError("No reasonable number of cases is enough.")
    low = high // 2
    while high - low > 1:
        middle = (low + high) // 2
        if fits(middle):
            high = middle
        else:
            low = middle
    return high


def kappa_model(kappa: float, positive: float) -> np.ndarray:
    """2 x 2 table of two readers who call positive equally often and have this kappa."""
    p, q = positive, 1 - positive
    table = np.array([[q * q + kappa * p * q, p * q * (1 - kappa)]] * 2)
    table[1] = [p * q * (1 - kappa), p * p + kappa * p * q]
    if (table < -1e-12).any():
        raise ValueError("That kappa is impossible at this share of positives.")
    return np.maximum(table, 0)


def cases_for_kappa(
    kappa: float, positive: float, half_width: float, level: float = 0.95
) -> int:
    """Two readers, positive or negative. Large-sample formula, so treat small answers with care."""
    p = kappa_model(kappa, positive)
    w = weight_matrix(2)
    row, col = p.sum(1), p.sum(0)
    expected = (np.outer(row, col) * w).sum()
    pull = (w @ col)[:, None] + (row @ w)[None, :]
    spread = (p * (w - pull * (1 - kappa)) ** 2).sum() - (kappa - expected * (1 - kappa)) ** 2
    unit = np.sqrt(max(spread, 0)) / (1 - expected)
    return max(2, int(np.ceil((_z(level) * unit / half_width) ** 2 - 1e-9)))


def cases_for_icc(rho: float, readers: int, half_width: float, level: float = 0.95) -> int:
    """Bonett (2002), for a one-way ICC of single scores."""
    if readers < 2:
        raise ValueError("At least two readers are needed.")
    width = 2 * half_width
    n = (
        8
        * _z(level) ** 2
        * (1 - rho) ** 2
        * (1 + (readers - 1) * rho) ** 2
        / (readers * (readers - 1) * width**2)
        + 1
    )
    if readers == 2 and rho >= 0.7:
        n += 5 * rho  # Bonett's correction for two raters and a high ICC
    return max(3, int(np.ceil(n - 1e-9)))


def cases_for_limits(half_width_in_sd: float, level: float = 0.95) -> int:
    """Bland-Altman: half width of the interval around each limit, in SDs of the differences."""

    def fits(n):
        return _z(level) * np.sqrt(1 / n + 1.96**2 / (2 * (n - 1))) <= half_width_in_sd

    return _smallest(fits, 3)


def cases_for_one_more_reader(
    sd_per_case: float,
    margin: float,
    true_index: float = 0.0,
    power: float = 0.8,
    level: float = 0.95,
    se_readers: float = 0.0,
) -> int | None:
    """Cases needed for the index interval to stay above -margin.

    `sd_per_case` and `se_readers` come from a pilot table. The reader part does not shrink with
    more cases. If it uses up the whole margin, the answer is None: more readers are needed.
    """
    room = margin + true_index
    if room <= 0:
        return None
    z = _z(level) + norm.ppf(power)
    left = (room / z) ** 2 - se_readers**2
    return max(2, int(np.ceil(sd_per_case**2 / left - 1e-9))) if left > 0 else None


def design_effect(cases_per_slide: float, similarity: float) -> float:
    """How many times more regions are needed when regions of one slide resemble each other."""
    return 1 + (cases_per_slide - 1) * similarity
