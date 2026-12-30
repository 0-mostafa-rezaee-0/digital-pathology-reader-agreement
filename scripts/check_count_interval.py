"""Does the wide interval also keep its promise when the scores are counts? (simulated readers)

    python scripts/check_count_interval.py

The invented study looks like the cat study: 105 regions, 11 readers, about 12 cells per region, and
readers whose totals differ up to threefold. The invented algorithm counts too many cells, by exactly
the amount that puts its true index at minus the margin. Such an algorithm should almost never pass.
"""

import json
from pathlib import Path

import numpy as np

from reader_agreement import one_more_reader

OUT = Path(__file__).resolve().parents[1] / "results" / "count_interval_check.json"
READERS, CASES, MARGIN = 11, 105, 1.0
CELLS, BETWEEN = 12.0, 0.55  # typical region, and how much regions differ (log scale)
GENEROUS, SLIP = 0.28, 0.25  # how much readers differ, and each reader's own error (log scale)


def study(rng, cases, readers, factor):
    """Counts of the readers, and of an algorithm that multiplies the true number by `factor`."""
    true = CELLS * np.exp(rng.normal(-(BETWEEN**2) / 2, BETWEEN, cases))
    habit = np.exp(rng.normal(0, GENEROUS, readers))
    seen = true[:, None] * habit * np.exp(rng.normal(0, SLIP, (cases, readers)))
    program = factor * true * np.exp(rng.normal(0, SLIP, cases))
    return rng.poisson(seen * 0.9).astype(float), rng.poisson(program * 0.9).astype(float)


def true_index(factor, seed=5):
    """Two fresh readers and the algorithm on two million regions."""
    rng = np.random.default_rng(seed)
    cases = 2_000_000
    true = CELLS * np.exp(rng.normal(-(BETWEEN**2) / 2, BETWEEN, cases))
    a, b = (
        rng.poisson(0.9 * true * np.exp(rng.normal(0, GENEROUS, cases) + rng.normal(0, SLIP, cases)))
        for _ in range(2)
    )
    program = rng.poisson(0.9 * factor * true * np.exp(rng.normal(0, SLIP, cases)))
    return float(np.abs(a - b).mean() - np.abs(program - a).mean())


def factor_for(target):
    low, high = 1.0, 3.0
    for _ in range(25):
        middle = (low + high) / 2
        low, high = (middle, high) if true_index(middle) > target else (low, middle)
    return (low + high) / 2


def main(studies=2000):
    rows = []
    for target in (-MARGIN, 0.0):
        factor = factor_for(target)
        rng = np.random.default_rng(77)
        hits = np.zeros(4)
        for s in range(studies):
            ratings, program = study(rng, CASES, READERS, factor)
            r = one_more_reader(ratings, program, "gap", margin=MARGIN, reps=500, seed=s + 1)
            for i, name in enumerate(("ci_cases", "ci_readers")):
                low, high = r[name]
                hits[i] += low <= target <= high
                hits[2 + i] += low > -MARGIN
        share = hits / studies
        rows.append(
            dict(true_index=target, algorithm_factor=factor, readers=READERS, cases=CASES, studies=studies,
                 covered_cases_only=share[0], covered_with_readers=share[1],
                 passed_cases_only=share[2], passed_with_readers=share[3])
        )  # fmt: skip
        print(rows[-1])
    note = f"Simulated counts. Margin {MARGIN:g} cell. At a true index of -{MARGIN:g} a pass is a mistake."
    OUT.write_text(json.dumps(dict(note=note, rows=rows), indent=2) + "\n")


if __name__ == "__main__":
    main()
