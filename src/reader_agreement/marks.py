"""Do two raters mark the same objects, for example the same cells?

Two people can count 12 cells each and mean 24 different cells. A count cannot show that. Here the
marks of two raters are paired one to one, and only pairs closer than a limit are a match.
"""

from collections import Counter

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.sparse.csgraph import connected_components
from scipy.spatial.distance import cdist


def matched(a, b, limit: float) -> int:
    """The largest possible number of one-to-one pairs whose marks lie within `limit`."""
    a, b = np.asarray(a, float).reshape(-1, 2), np.asarray(b, float).reshape(-1, 2)
    if not len(a) or not len(b):
        return 0
    near = cdist(a, b) <= limit
    rows, columns = linear_sum_assignment(near, maximize=True)
    return int(near[rows, columns].sum())


def f1(a, b, limit: float) -> float:
    """Share of all marks that have a partner: 1 when every mark has one, 0 when none has.

    Neither rater is the truth, and swapping them changes nothing. Two raters who both mark nothing
    give no evidence about marks, so the result is NaN.
    """
    total = len(a) + len(b)
    return 2 * matched(a, b, limit) / total if total else float("nan")


def f1_table(marks: list[list], limit: float) -> np.ndarray:
    """cases x raters x raters. `marks[case][rater]` is a list of (x, y)."""
    n, k = len(marks), len(marks[0])
    out = np.full((n, k, k), np.nan)
    for i, case in enumerate(marks):
        for a in range(k):
            for b in range(a + 1, k):
                out[i, a, b] = out[i, b, a] = f1(case[a], case[b], limit)
    return out


def majority(marks: list[list], reach: float = 2.0) -> list[tuple]:
    """Objects that more than half of the raters marked, as (x, y, label).

    `marks[rater]` is a list of (x, y, label). Marks closer than `reach` are chained into one object.
    Its place is the mean of its marks and its label the most common one.
    """
    who = np.array([r for r, each in enumerate(marks) for _ in each])
    if not len(who):
        return []
    points = np.array([m[:2] for each in marks for m in each], float)
    labels = [m[2] for each in marks for m in each]
    n, group = connected_components(cdist(points, points) <= reach, directed=False)
    found = []
    for g in range(n):
        inside = np.flatnonzero(group == g)
        if len(set(who[inside])) > len(marks) / 2:
            label = Counter(labels[i] for i in inside).most_common(1)[0][0]
            found.append((*points[inside].mean(0), label))
    return found
