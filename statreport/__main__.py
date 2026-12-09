"""statreport CLI.

    python -m statreport data.csv                         overview, descriptives, correlations, categories
    python -m statreport data.csv --target price          + OLS regression of price on all other numeric columns
    python -m statreport data.csv -t price -p area rooms  + regression on chosen predictors
    python -m statreport data.csv -o report.html          write HTML (or .md) instead of printing Markdown
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .data import load
from .report import build


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="statreport", description="Statistical report from a CSV file.")
    ap.add_argument("csv", help="input CSV (delimiter is detected)")
    ap.add_argument("-t", "--target", help="numeric column to explain with a linear regression")
    ap.add_argument("-p", "--predictors", nargs="+", help="predictor columns (default: all other numeric)")
    ap.add_argument("-o", "--output", help="write to FILE (.html or .md); default: Markdown to stdout")
    ap.add_argument("--title", help="report title")
    ap.add_argument("--version", action="version", version=f"statreport {__version__}")
    a = ap.parse_args(argv)
    try:
        ds = load(Path(a.csv))
        rep = build(ds, a.target, a.predictors, a.title or f"Statistical report: {Path(a.csv).name}")
    except (OSError, ValueError) as e:
        print(f"statreport: {e}", file=sys.stderr)
        return 2
    if a.output:
        out = Path(a.output)
        out.write_text(rep.html() if out.suffix.lower() in (".html", ".htm") else rep.markdown(), encoding="utf-8")
        print(f"wrote {out}")
    else:
        sys.stdout.write(rep.markdown())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
