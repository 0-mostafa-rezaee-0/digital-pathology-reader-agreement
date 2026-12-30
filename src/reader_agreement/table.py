"""The rating table: one row per case, one column per reader, and perhaps an algorithm."""

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

CASE = re.compile(r"^(case|case[ _-]?id|id|item|region|roi|no\.?)$", re.I)
CLUSTER = re.compile(r"^(slide|patient|cluster|group|wsi)([ _-]?id)?$", re.I)
ALGORITHM = re.compile(r"^(algorithm|algo|ai|model|software|computer)([ _-].*)?$", re.I)
NOT_A_READER = re.compile(r"^(age|sex|gender|date|time|notes?|comments?|batch|site|diagnosis)$", re.I)
MISSING = {"", "na", "n/a", "nan", "null", "none", "."}
NUMBER = re.compile(r"^[+-]?(\d+([.,]\d+)?|[.,]\d+)(e[+-]?\d+)?$", re.I)
MAX_LABELS = 12


@dataclass
class Table:
    """Ratings as numbers. NaN marks a case that a reader did not score."""

    ratings: np.ndarray  # cases x readers
    readers: list[str]
    algorithm: np.ndarray | None = None
    clusters: np.ndarray | None = None  # integer label per case; None means one case per cluster
    labels: list[str] | None = None  # category names; ratings are then positions in this list
    cases: list[str] = field(default_factory=list)
    ignored: list[str] = field(default_factory=list)  # columns that were not used

    def __post_init__(self):
        self.ratings = np.asarray(self.ratings, float)
        if self.ratings.ndim != 2:
            raise ValueError("ratings must be a table of cases by readers")
        n = len(self.ratings)
        if self.algorithm is not None:
            self.algorithm = np.asarray(self.algorithm, float)
            if len(self.algorithm) != n:
                raise ValueError("the algorithm needs one score per case")
        if self.clusters is None:
            self.clusters = np.arange(n)
        else:
            self.clusters = np.unique(np.asarray(self.clusters), return_inverse=True)[1]
        if len(self.clusters) != n:
            raise ValueError("clusters need one label per case")

    @property
    def n_cases(self) -> int:
        return self.ratings.shape[0]

    @property
    def n_readers(self) -> int:
        return self.ratings.shape[1]

    @property
    def n_clusters(self) -> int:
        return int(self.clusters.max()) + 1 if self.n_cases else 0

    @property
    def values(self) -> np.ndarray:
        """Every distinct score that a reader or the algorithm used, in order."""
        parts = [self.ratings.ravel()]
        if self.algorithm is not None:
            parts.append(self.algorithm)
        joined = np.concatenate(parts)
        return np.unique(joined[~np.isnan(joined)])


def natural_key(label: str):
    """Sort "0, 0+, 1+, 10" the way a person would."""
    found = re.match(r"^\s*(-?\d+(?:\.\d+)?)(.*)$", label)
    return (0, float(found[1]), found[2]) if found else (1, 0.0, label)


def _number(text: str) -> float | None:
    """A plain number. A decimal comma is accepted, as in 12,5."""
    return float(text.replace(",", ".")) if NUMBER.match(text) else None


def from_rows(
    rows: list[list[str]],
    algorithm: str | None = None,
    cluster: str | None = None,
    case: str | None = None,
    order: list[str] | None = None,
    readers: list[str] | None = None,
) -> Table:
    """Build a table from text cells. The first row holds the column names.

    Without `readers`, every column counts as a reader unless its name says otherwise (case, slide,
    patient, age, date and the like) or it is empty.
    """
    rows = [[cell.strip() for cell in row] for row in rows if any(cell.strip() for cell in row)]
    if len(rows) < 2:
        raise ValueError("The table needs a header row and at least one case.")
    header, body = rows[0], rows[1:]
    if len(set(header)) != len(header):
        raise ValueError("Two columns have the same name.")
    for i, row in enumerate(body, 2):
        if len(row) != len(header):
            raise ValueError(f"Row {i} has {len(row)} cells, but the header has {len(header)}.")

    def pick(name, pattern):
        if name is not None:
            if name not in header:
                raise ValueError(f"There is no column named {name!r}.")
            return name
        return next((h for h in header if pattern.match(h)), None)

    case, cluster = pick(case, CASE), pick(cluster, CLUSTER)
    algorithm = pick(algorithm, ALGORITHM)
    column = {h: [row[i] for row in body] for i, h in enumerate(header)}
    for name in readers or []:
        if name not in header:
            raise ValueError(f"There is no column named {name!r}.")

    def is_reader(name):
        if name in {case, cluster, algorithm}:
            return False
        if all(c.lower() in MISSING for c in column[name]):
            return False
        if readers is not None:
            return name in readers
        return not (CLUSTER.match(name) or NOT_A_READER.match(name))

    readers = [h for h in header if is_reader(h)]
    if len(readers) < 2:
        raise ValueError("At least two reader columns with scores are needed.")

    scored = readers + ([algorithm] if algorithm else [])
    cells = {c for h in scored for c in column[h] if c.lower() not in MISSING}
    labels = None
    if order or any(_number(c) is None for c in cells):
        limit = next((c for c in sorted(cells) if c[0] in "<>≤≥~"), None)
        if limit and not order:
            raise ValueError(f'"{limit}" is not a number. Replace it with one, or leave the cell empty.')
        labels = list(order) if order else sorted(cells, key=natural_key)
        if len(labels) > MAX_LABELS:
            odd = next(c for c in labels[::-1] if _number(c) is None)
            raise ValueError(f'Some scores are not numbers, for example "{odd}".')
        unknown = cells - set(labels)
        if unknown:
            raise ValueError(f"Not in the given order: {', '.join(sorted(unknown))}.")

    def convert(text):
        if text.lower() in MISSING:
            return np.nan
        return float(labels.index(text)) if labels else _number(text)

    return Table(
        ratings=np.array([[convert(column[h][i]) for h in readers] for i in range(len(body))]),
        readers=readers,
        algorithm=np.array([convert(c) for c in column[algorithm]]) if algorithm else None,
        clusters=column[cluster] if cluster else None,
        labels=labels,
        cases=column[case] if case else [str(i + 1) for i in range(len(body))],
        ignored=[h for h in header if h not in {case, cluster, algorithm, *readers}],
    )


def read_csv(path, **roles) -> Table:
    text = Path(path).read_text(encoding="utf-8-sig")
    first = text.split("\n", 1)[0]
    separator = max(",;\t", key=first.count)
    return from_rows(list(csv.reader(text.splitlines(), delimiter=separator)), **roles)
