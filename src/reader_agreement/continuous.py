"""Agreement for numbers: intraclass correlations, limits of agreement and concordance."""

import numpy as np
from scipy.stats import f as f_dist
from scipy.stats import t as t_dist

ICC_FORMS = ["ICC(1,1)", "ICC(2,1)", "ICC(3,1)", "ICC(1,k)", "ICC(2,k)", "ICC(3,k)"]


def anova_sums(ratings) -> np.ndarray:
    """Per case: 1, squared row total, sum of squares, then each reader's score."""
    ratings = np.asarray(ratings, float)
    return np.column_stack(
        [np.ones(len(ratings)), ratings.sum(1) ** 2, (ratings**2).sum(1), ratings]
    )


def mean_squares(sums):
    """Mean squares between cases, between readers, for error, and within cases."""
    n, row2, square, columns = sums[..., 0], sums[..., 1], sums[..., 2], sums[..., 3:]
    k = columns.shape[-1]
    correction = columns.sum(-1) ** 2 / (n * k)
    cases = row2 / k - correction
    readers = (columns**2).sum(-1) / n - correction
    error = np.maximum(square - correction - cases - readers, 0)
    return (
        cases / (n - 1),
        readers / (k - 1),
        error / ((n - 1) * (k - 1)),
        (readers + error) / (n * (k - 1)),
    )


def icc_values(sums) -> dict:
    """The six forms of Shrout and Fleiss (1979)."""
    n, k = sums[..., 0], sums.shape[-1] - 3
    msr, msc, mse, msw = mean_squares(sums)
    return {
        "ICC(1,1)": (msr - msw) / (msr + (k - 1) * msw),
        "ICC(2,1)": (msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n),
        "ICC(3,1)": (msr - mse) / (msr + (k - 1) * mse),
        "ICC(1,k)": (msr - msw) / msr,
        "ICC(2,k)": (msr - mse) / (msr + (msc - mse) / n),
        "ICC(3,k)": (msr - mse) / msr,
    }


def icc(ratings, level: float = 0.95) -> dict:
    """All six forms with the classical F-based intervals. Needs complete rows, one per cluster."""
    ratings = np.asarray(ratings, float)
    if np.isnan(ratings).any():
        raise ValueError("ICC needs a score from every reader for every case")
    n, k = ratings.shape
    total = anova_sums(ratings).sum(0)
    msr, msc, mse, msw = (float(v) for v in mean_squares(total))
    with np.errstate(divide="ignore", invalid="ignore"):
        value = {name: float(v) for name, v in icc_values(total).items()}
        tail = 1 - (1 - level) / 2

        def simple(ratio, df1, df2):
            low = ratio / f_dist.ppf(tail, df1, df2)
            high = ratio * f_dist.ppf(tail, df2, df1)
            single = [(low - 1) / (low + k - 1), (high - 1) / (high + k - 1)]
            return single, [1 - 1 / low, 1 - 1 / high]

        one, one_k = simple(np.float64(msr) / msw, n - 1, n * (k - 1))
        three, three_k = simple(np.float64(msr) / mse, n - 1, (n - 1) * (k - 1))
        two = _icc2_interval(n, k, msr, msc, mse, value["ICC(2,1)"], tail)
        two_k = [k * v / (1 + (k - 1) * v) for v in two]
    intervals = dict(zip(ICC_FORMS, [one, two, three, one_k, two_k, three_k], strict=True))
    return {name: dict(value=value[name], ci=[float(v) for v in intervals[name]]) for name in value}


def _icc2_interval(n, k, msr, msc, mse, rho, tail):
    if not rho < 1 - 1e-12:  # perfect agreement, or nothing to compare
        return [float("nan"), float("nan")]
    a = k * rho / (n * (1 - rho))
    b = 1 + k * rho * (n - 1) / (n * (1 - rho))
    df = (a * msc + b * mse) ** 2 / (
        (a * msc) ** 2 / (k - 1) + (b * mse) ** 2 / ((n - 1) * (k - 1))
    )
    fl, fu = f_dist.ppf(tail, n - 1, df), f_dist.ppf(tail, df, n - 1)
    rest = k * msc + (k * n - k - n) * mse
    low = n * (msr - fl * mse) / (fl * rest + n * msr)
    high = n * (fu * msr - mse) / (rest + n * fu * msr)
    return [low, high]


def variance_parts(sums) -> dict:
    """Split the variance into cases, readers and the rest (two-way random model)."""
    n, k = sums[..., 0], sums.shape[-1] - 3
    msr, msc, mse, _ = mean_squares(sums)
    return dict(
        cases=np.maximum((msr - mse) / k, 0), readers=np.maximum((msc - mse) / n, 0), rest=mse
    )


def reader_gap(sums):
    """Two randomly chosen readers differ by less than this on about 95% of cases.

    This is the reproducibility coefficient, 1.96 x sqrt(2 x (reader variance + rest)).
    """
    part = variance_parts(sums)
    return 1.96 * np.sqrt(2 * (part["readers"] + part["rest"]))


def two_way_sums(a, b) -> np.ndarray:
    a, b = np.asarray(a, float), np.asarray(b, float)
    keep = ~(np.isnan(a) | np.isnan(b))
    a, b = np.where(keep, a, 0), np.where(keep, b, 0)
    return np.column_stack([keep, a, b, a * a, b * b, a * b])


def _moments(sums):
    n = sums[..., 0]
    ma, mb = sums[..., 1] / n, sums[..., 2] / n
    return (
        ma,
        mb,
        sums[..., 3] / n - ma**2,
        sums[..., 4] / n - mb**2,
        sums[..., 5] / n - ma * mb,
    )


def pearson(sums):
    _, _, va, vb, cab = _moments(sums)
    return cab / np.sqrt(va * vb)


def concordance(sums):
    """Lin's concordance correlation: correlation, lowered by any shift or change of scale."""
    ma, mb, va, vb, cab = _moments(sums)
    return 2 * cab / (va + vb + (ma - mb) ** 2)


def bland_altman(a, b, level: float = 0.95) -> dict:
    """Mean difference a - b and the limits that hold about 95% of the differences."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    keep = ~(np.isnan(a) | np.isnan(b))
    a, b = a[keep], b[keep]
    difference, middle = a - b, (a + b) / 2
    n = len(difference)
    bias, sd = float(difference.mean()), float(difference.std(ddof=1))
    t = t_dist.ppf((1 + level) / 2, n - 1)
    se_bias = sd / np.sqrt(n)
    se_limit = sd * np.sqrt(1 / n + 1.96**2 / (2 * (n - 1)))
    low, high = bias - 1.96 * sd, bias + 1.96 * sd
    spread = ((middle - middle.mean()) ** 2).sum()
    slope = float((difference * (middle - middle.mean())).sum() / spread) if spread else None
    return dict(
        n=n,
        bias=bias,
        sd=sd,
        bias_ci=[bias - t * se_bias, bias + t * se_bias],
        lower=low,
        lower_ci=[low - t * se_limit, low + t * se_limit],
        upper=high,
        upper_ci=[high - t * se_limit, high + t * se_limit],
        slope=slope,
    )
