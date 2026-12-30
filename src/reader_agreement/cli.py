"""Command line: reader-agreement ratings.csv --cutoff 2 --margin 0.05"""

import argparse
import json
import math

from .report import analyze
from .table import read_csv


def clean(value):
    """JSON has no NaN, so an undefined number becomes null."""
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [clean(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Agreement between readers and an algorithm.")
    parser.add_argument("csv", help="one row per case, one column per reader")
    parser.add_argument("--algorithm", help="name of the algorithm's column")
    parser.add_argument("--cluster", help="name of the slide or patient column")
    parser.add_argument("--case", help="name of the case column")
    parser.add_argument("--readers", help="reader columns, separated by commas (default: guess)")
    parser.add_argument("--order", help="categories from low to high, separated by commas")
    parser.add_argument("--kind", choices=["categories", "numbers"])
    parser.add_argument("--cutoff", help="positive means at or above this score")
    parser.add_argument("--margin", type=float, help="how much less agreement is acceptable")
    parser.add_argument("--reps", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args(argv)
    try:
        order = args.order.split(",") if args.order else None
        table = read_csv(
            args.csv,
            algorithm=args.algorithm,
            cluster=args.cluster,
            case=args.case,
            order=order,
            readers=args.readers.split(",") if args.readers else None,
        )
        cutoff = args.cutoff
        if cutoff is not None:
            cutoff = float(table.labels.index(cutoff) if table.labels else cutoff)
        result = analyze(table, args.kind, cutoff, args.margin, args.reps, args.seed)
    except (ValueError, OSError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(clean(result), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
