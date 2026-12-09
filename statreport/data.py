"""Loading a CSV into typed columns: numbers, categories, missing values."""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from pathlib import Path

MISSING = {"", "na", "n/a", "nan", "null", "none", "-", "?"}


THOUSANDS = re.compile(r"^[-+]?\d{1,3}(,\d{3})+(\.\d+)?$")


def _num(v: str) -> float | None:
    """'1,234.5' -> 1234.5, '12%' -> 0.12, '' / 'NA' -> None; anything else non-numeric raises ValueError."""
    v = v.strip()
    if v.lower() in MISSING:
        return None
    if THOUSANDS.match(v):
        v = v.replace(",", "")
    if v.endswith("%"):
        return float(v[:-1]) / 100
    return float(v)


@dataclass
class Column:
    name: str
    raw: list[str]
    kind: str = "text"                     # numeric | categorical | text
    values: list = field(default_factory=list)
    missing: int = 0

    @property
    def present(self) -> list:
        return [v for v in self.values if v is not None]


@dataclass
class Dataset:
    columns: dict[str, Column]
    n_rows: int

    def numeric(self) -> list[str]:
        return [c.name for c in self.columns.values() if c.kind == "numeric"]

    def categorical(self) -> list[str]:
        return [c.name for c in self.columns.values() if c.kind == "categorical"]

    def complete_rows(self, names: list[str]) -> list[list[float]]:
        """Rows where all `names` are present (listwise deletion)."""
        cols = [self.columns[n].values for n in names]
        return [list(r) for r in zip(*cols) if all(v is not None for v in r)]


def infer(col: Column, max_categories: int = 20) -> Column:
    nums, ok = [], True
    for v in col.raw:
        try:
            nums.append(_num(v))
        except ValueError:
            ok = False
            break
    if ok and any(x is not None for x in nums):
        col.kind, col.values = "numeric", nums
    else:
        vals = [None if v.strip().lower() in MISSING else v.strip() for v in col.raw]
        distinct = {v for v in vals if v is not None}
        col.kind = "categorical" if 0 < len(distinct) <= max(max_categories, 2) else "text"
        col.values = vals
    col.missing = sum(1 for v in col.values if v is None)
    return col


def load(source: str | Path, delimiter: str | None = None) -> Dataset:
    text = Path(source).read_text(encoding="utf-8-sig") if not isinstance(source, str) or "\n" not in source \
        else source
    if delimiter is None:
        try:
            delimiter = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|").delimiter
        except csv.Error:
            delimiter = ","
    rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    if not rows:
        raise ValueError("empty file")
    header, body = rows[0], [r for r in rows[1:] if any(c.strip() for c in r)]
    seen: dict[str, int] = {}
    names = []
    for h in header:
        h = h.strip() or "column"
        seen[h] = seen.get(h, 0) + 1
        names.append(h if seen[h] == 1 else f"{h}_{seen[h]}")
    cols = {n: Column(n, [r[i] if i < len(r) else "" for r in body]) for i, n in enumerate(names)}
    for c in cols.values():
        infer(c)
    return Dataset(cols, len(body))
