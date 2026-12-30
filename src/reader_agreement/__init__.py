"""Compare a digital score with several human readers."""

from .one_more_reader import every_reader_as_candidate, one_more_reader
from .report import analyze
from .table import Table, from_rows, read_csv

__all__ = [
    "Table",
    "analyze",
    "every_reader_as_candidate",
    "from_rows",
    "one_more_reader",
    "read_csv",
]
