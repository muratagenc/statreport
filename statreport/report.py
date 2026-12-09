"""Builds the report: Markdown text and a self-contained HTML page with inline SVG charts."""
from __future__ import annotations

import html
import math
from dataclasses import dataclass, field

from . import stats
from .data import Dataset


def fmt(x, digits: int = 4) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "—"
    if isinstance(x, int):
        return str(x)
    if x != 0 and (abs(x) < 1e-3 or abs(x) >= 1e6):
        return f"{x:.{digits - 1}e}"
    return f"{x:.{digits}g}" if abs(x) >= 1 else f"{x:.{digits}f}".rstrip("0").rstrip(".")


def pfmt(p: float) -> str:
    if p is None or math.isnan(p):
        return "—"
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def stars(p: float) -> str:
    if p is None or math.isnan(p):
        return ""
    return "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""


@dataclass
class Report:
    title: str
    sections: list[tuple[str, str, str]] = field(default_factory=list)   # (heading, markdown, html)

    def add(self, heading: str, md: str, htm: str | None = None) -> None:
        self.sections.append((heading, md, htm if htm is not None else "<pre>" + html.escape(md) + "</pre>"))

    def markdown(self) -> str:
        return f"# {self.title}\n\n" + "\n\n".join(f"## {h}\n\n{m}" for h, m, _ in self.sections) + "\n"

    def html(self) -> str:
        body = "\n".join(f"<section><h2>{html.escape(h)}</h2>\n{x}</section>" for h, _, x in self.sections)
        return (f"<!doctype html><html><head><meta charset='utf-8'><title>{html.escape(self.title)}</title>"
                "<style>body{font:15px/1.5 system-ui,sans-serif;max-width:1000px;margin:2em auto;padding:0 1em;"
                "color:#1d2330}table{border-collapse:collapse;margin:.5em 0 1em}td,th{border:1px solid #d5d9e0;"
                "padding:3px 8px;text-align:right}th{background:#f1f3f7}td:first-child,th:first-child{text-align:left}"
                "svg{background:#fafbfc;border:1px solid #e3e6eb;margin:4px}.note{color:#5a6270;font-size:13px}"
                f"</style></head><body><h1>{html.escape(self.title)}</h1>\n{body}\n</body></html>")


def table(header: list[str], rows: list[list]) -> tuple[str, str]:
    md = "| " + " | ".join(header) + " |\n|" + "|".join("---" for _ in header) + "|\n"
    md += "\n".join("| " + " | ".join(str(c) for c in r) + " |" for r in rows)
    ht = "<table><tr>" + "".join(f"<th>{html.escape(h)}</th>" for h in header) + "</tr>"
    ht += "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return md, ht + "</table>"


# --------------------------------------------------------------------------------------------- SVG charts
def histogram_svg(xs: list[float], title: str, bins: int = 20, w: int = 300, h: int = 170) -> str:
    lo, hi = min(xs), max(xs)
    if hi == lo:
        hi = lo + 1
    bins = max(5, min(bins, int(math.sqrt(len(xs))) + 1))
    counts = [0] * bins
    for x in xs:
        counts[min(bins - 1, int((x - lo) / (hi - lo) * bins))] += 1
    top, bw = max(counts), (w - 20) / bins
    bars = "".join(f"<rect x='{10 + i * bw:.1f}' y='{h - 20 - c / top * (h - 45):.1f}' width='{bw - 1:.1f}' "
                   f"height='{c / top * (h - 45):.1f}' fill='#4c78a8'/>" for i, c in enumerate(counts))
    return (f"<svg width='{w}' height='{h}' role='img'><title>{html.escape(title)}</title>"
            f"<text x='10' y='16' font-size='12'>{html.escape(title)}</text>{bars}"
            f"<text x='10' y='{h - 5}' font-size='10'>{fmt(lo)}</text>"
            f"<text x='{w - 10}' y='{h - 5}' font-size='10' text-anchor='end'>{fmt(max(xs))}</text></svg>")


def scatter_svg(xs: list[float], ys: list[float], title: str, line: tuple[float, float] | None = None,
                w: int = 300, h: int = 220) -> str:
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    x1, y1 = (x1 if x1 > x0 else x0 + 1), (y1 if y1 > y0 else y0 + 1)
    sx = lambda x: 30 + (x - x0) / (x1 - x0) * (w - 40)            # noqa: E731
    sy = lambda y: h - 20 - (y - y0) / (y1 - y0) * (h - 45)        # noqa: E731
    pts = "".join(f"<circle cx='{sx(x):.1f}' cy='{sy(y):.1f}' r='2.2' fill='#4c78a8' fill-opacity='.6'/>"
                  for x, y in list(zip(xs, ys))[:2000])
    ln = ""
    if line:
        a, b = line
        ln = (f"<line x1='{sx(x0):.1f}' y1='{sy(a + b * x0):.1f}' x2='{sx(x1):.1f}' y2='{sy(a + b * x1):.1f}' "
              "stroke='#e45756' stroke-width='2'/>")
    return (f"<svg width='{w}' height='{h}' role='img'><title>{html.escape(title)}</title>"
            f"<text x='10' y='16' font-size='12'>{html.escape(title)}</text>{pts}{ln}</svg>")


# --------------------------------------------------------------------------------------------- the report
def build(ds: Dataset, target: str | None = None, predictors: list[str] | None = None,
          title: str = "Statistical report") -> Report:
    rep = Report(title)
    num, cat = ds.numeric(), ds.categorical()

    rows = [[c.name, c.kind, len(c.present), c.missing,
             f"{100 * c.missing / ds.n_rows:.1f}%" if ds.n_rows else "—"] for c in ds.columns.values()]
    md, ht = table(["column", "type", "values", "missing", "missing %"], rows)
    rep.add("Overview", f"{ds.n_rows} rows, {len(ds.columns)} columns ({len(num)} numeric, {len(cat)} "
                        f"categorical).\n\n{md}", f"<p>{ds.n_rows} rows, {len(ds.columns)} columns.</p>{ht}")

    if num:
        rows, charts = [], []
        for n in num:
            xs = ds.columns[n].present
            d = stats.describe(xs)
            rows.append([n] + [fmt(d[k]) for k in ("n", "mean", "std", "min", "q1", "median", "q3", "max",
                                                    "skew", "kurtosis")] + [d["outliers"]])
            charts.append(histogram_svg(xs, n))
        md, ht = table(["column", "n", "mean", "std", "min", "Q1", "median", "Q3", "max", "skew", "ex. kurtosis",
                        "outliers (1.5 IQR)"], rows)
        rep.add("Numeric columns", md, ht + "<div>" + "".join(charts) + "</div>")

    if len(num) >= 2:
        rows, notes = [], []
        for a in num:
            r_row = [a]
            for b in num:
                pair = ds.complete_rows([a, b])
                r = stats.pearson([p[0] for p in pair], [p[1] for p in pair]) if len(pair) > 2 else float("nan")
                r_row.append(fmt(r, 3) + stars(stats.corr_pvalue(r, len(pair))) if a != b else "1")
                if a < b and not math.isnan(r) and abs(r) >= 0.7:
                    notes.append(f"- **{a}** and **{b}** are strongly correlated (r = {r:.2f}, n = {len(pair)}).")
            rows.append(r_row)
        md, ht = table([""] + num, rows)
        txt = md + "\n\n_Pearson r; * p<0.05, ** p<0.01, *** p<0.001 (pairwise complete rows)._"
        if notes:
            txt += "\n\n" + "\n".join(notes)
        rep.add("Correlations", txt, ht + "<p class='note'>Pearson r; * p&lt;0.05, ** p&lt;0.01, *** p&lt;0.001."
                                    "</p>" + "".join(f"<p>{html.escape(n.replace('**', ''))}</p>" for n in notes))

    for c in cat:
        counts: dict[str, int] = {}
        for v in ds.columns[c].present:
            counts[v] = counts.get(v, 0) + 1
        rows = [[k, v, f"{100 * v / max(1, sum(counts.values())):.1f}%"] for k, v in
                sorted(counts.items(), key=lambda kv: -kv[1])]
        md, ht = table([c, "count", "share"], rows)
        extra_md, extra_ht = "", ""
        if target and target in num and 2 <= len(counts) <= 20:
            a = anova(ds, c, target)
            if a:
                extra_md = (f"\n\nOne-way ANOVA of **{target}** by **{c}**: F({a['df1']}, {a['df2']}) = "
                            f"{fmt(a['f'])}, p {pfmt(a['p'])}, eta² = {fmt(a['eta2'], 3)}.")
                extra_ht = f"<p>{html.escape(extra_md.strip().replace('**', ''))}</p>"
        rep.add(f"Categories: {c}", md + extra_md, ht + extra_ht)

    if target:
        if target not in num:
            raise ValueError(f"target '{target}' is not a numeric column")
        preds = predictors or [n for n in num if n != target]
        bad = [p for p in preds if p not in num]
        if bad:
            raise ValueError(f"predictors must be numeric: {bad}")
        rows_ = ds.complete_rows([target] + preds)
        y = [r[0] for r in rows_]
        xs = [[r[i + 1] for r in rows_] for i in range(len(preds))]
        res = stats.ols(y, xs, preds)
        rows = [[nm, fmt(b), fmt(s), fmt(t, 3), pfmt(p) + " " + stars(p)]
                for nm, b, s, t, p in zip(res.names, res.coef, res.se, res.t, res.p)]
        md, ht = table(["term", "coefficient", "std. error", "t", "p"], rows)
        dw_note = ("no strong autocorrelation" if 1.5 <= res.durbin_watson <= 2.5 else
                   "residuals look autocorrelated: rows may be time-ordered")
        summary = (f"Linear regression of **{target}** on {', '.join(preds)} using {res.n} complete rows.\n\n"
                   f"R² = {fmt(res.r2, 3)}, adjusted R² = {fmt(res.adj_r2, 3)}, F({res.k}, {res.n - res.k - 1}) = "
                   f"{fmt(res.f)}, p {pfmt(res.f_p)}. Durbin–Watson = {fmt(res.durbin_watson, 3)} ({dw_note}).")
        sig = [nm for nm, p in zip(res.names[1:], res.p[1:]) if p < 0.05]
        summary += ("\n\nSignificant predictors (p < 0.05): " + ", ".join(sig) + "." if sig else
                    "\n\nNo predictor is significant at p < 0.05.")
        charts = scatter_svg(res.fitted, y, f"{target}: actual vs fitted", (0.0, 1.0)) + \
            scatter_svg(res.fitted, res.residuals, "residuals vs fitted")
        if len(preds) == 1:
            charts = scatter_svg(xs[0], y, f"{target} vs {preds[0]}", (res.coef[0], res.coef[1])) + charts
        rep.add("Regression", summary + "\n\n" + md,
                "<p>" + html.escape(summary.replace("**", "")).replace("\n\n", "</p><p>") + "</p>" + ht +
                "<div>" + charts + "</div>")
    return rep


def anova(ds: Dataset, group: str, value: str) -> dict | None:
    groups: dict[str, list[float]] = {}
    for g, v in zip(ds.columns[group].values, ds.columns[value].values):
        if g is not None and v is not None:
            groups.setdefault(g, []).append(v)
    groups = {k: v for k, v in groups.items() if len(v) >= 2}
    if len(groups) < 2:
        return None
    allv = [x for v in groups.values() for x in v]
    gm = stats.mean(allv)
    ssb = math.fsum(len(v) * (stats.mean(v) - gm) ** 2 for v in groups.values())
    ssw = math.fsum((x - stats.mean(v)) ** 2 for v in groups.values() for x in v)
    df1, df2 = len(groups) - 1, len(allv) - len(groups)
    if df2 <= 0 or ssw == 0:
        return None
    f = (ssb / df1) / (ssw / df2)
    return {"f": f, "p": stats.f_sf(f, df1, df2), "df1": df1, "df2": df2, "eta2": ssb / (ssb + ssw)}
