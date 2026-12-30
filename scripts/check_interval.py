"""How often do the two intervals of the one-more-reader test tell the truth? (simulated readers)

    python scripts/check_interval.py --studies 1000 --out results/interval_check.json
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from reader_agreement import one_more_reader
from reader_agreement import simulate as sim

MARGIN = 0.05
SIZES = [(3, 100), (3, 400), (5, 100), (5, 400), (10, 100), (10, 400), (15, 400)]
SETTINGS = [
    dict(world=w, readers=k, cases=n, true_index=t)
    for w, t in [("bell curve", -MARGIN), ("bell curve", 0.0), ("two camps", -MARGIN)]
    for k, n in SIZES
]


def run(job):
    setting, studies, seed = job
    rng = np.random.default_rng(seed)
    camps = setting["world"] == "two camps"
    algorithm = sim.algorithm_with_index(setting["true_index"], sim.CAMPS if camps else None)
    truth = setting["true_index"]
    hits = dict(cases=0, readers=0, pass_cases=0, pass_readers=0)
    width = dict(cases=0.0, readers=0.0)
    for s in range(studies):
        hidden = sim.hidden_values(rng, setting["cases"])
        k = setting["readers"]
        habits = (
            [sim.CAMPS[i] for i in rng.integers(0, len(sim.CAMPS), k)]
            if camps
            else sim.draw_habits(rng, k)
        )
        ratings = sim.panel(rng, hidden, habits)
        found = one_more_reader(
            ratings, sim.score(rng, hidden, algorithm), "exact", margin=MARGIN, reps=500, seed=s + 1
        )
        for name in ("cases", "readers"):
            low, high = found[f"ci_{name}"]
            hits[name] += low <= truth <= high
            hits[f"pass_{name}"] += low > -MARGIN
            width[name] += high - low
    return setting, studies, hits, width


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studies", type=int, default=1000)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", default="results/interval_check.json")
    args = parser.parse_args()
    chunk = -(-args.studies // args.workers)
    jobs = [(s, chunk, 1000 * i + w) for i, s in enumerate(SETTINGS) for w in range(args.workers)]
    merged = {}
    with ProcessPoolExecutor(args.workers) as pool:
        for setting, studies, hits, width in pool.map(run, jobs):
            row = merged.setdefault(
                tuple(setting.values()), dict(setting, studies=0, hits={}, width={})
            )
            row["studies"] += studies
            for name, value in hits.items():
                row["hits"][name] = row["hits"].get(name, 0) + value
            for name, value in width.items():
                row["width"][name] = row["width"].get(name, 0) + value
    rows = []
    for row in merged.values():
        n = row["studies"]
        rows.append(
            dict(
                world=row["world"],
                readers=row["readers"],
                cases=row["cases"],
                true_index=row["true_index"],
                studies=n,
                covered_cases_only=row["hits"]["cases"] / n,
                covered_with_readers=row["hits"]["readers"] / n,
                passed_cases_only=row["hits"]["pass_cases"] / n,
                passed_with_readers=row["hits"]["pass_readers"] / n,
                mean_width_cases_only=row["width"]["cases"] / n,
                mean_width_with_readers=row["width"]["readers"] / n,
            )
        )
    note = "Simulated readers. Margin 0.05. At a true index of -0.05 a pass is a mistake."
    Path(args.out).write_text(json.dumps(dict(note=note, rows=rows), indent=2) + "\n")
    for r in rows:
        print(*(v if isinstance(v, str) else round(v, 3) for v in r.values()))


if __name__ == "__main__":
    main()
