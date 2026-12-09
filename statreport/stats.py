"""Numerical core, standard library only.

Descriptive statistics, Pearson correlation, ordinary least squares with standard errors, t/F tests,
p-values (Student t and F via the regularized incomplete beta function), and residual diagnostics.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


# ----------------------------------------------------------------------------------------------- descriptive
def mean(xs: list[float]) -> float:
    return math.fsum(xs) / len(xs)


def variance(xs: list[float], ddof: int = 1) -> float:
    if len(xs) <= ddof:
        return float("nan")
    m = mean(xs)
    return math.fsum((x - m) ** 2 for x in xs) / (len(xs) - ddof)


def stdev(xs: list[float]) -> float:
    return math.sqrt(variance(xs))


def quantile(xs: list[float], q: float) -> float:
    """Linear interpolation between closest ranks (same as numpy's default)."""
    s = sorted(xs)
    if not s:
        return float("nan")
    pos = (len(s) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def skewness(xs: list[float]) -> float:
    n = len(xs)
    if n < 3:
        return float("nan")
    m, s = mean(xs), stdev(xs)
    if s == 0:
        return 0.0
    return n / ((n - 1) * (n - 2)) * math.fsum(((x - m) / s) ** 3 for x in xs)


def kurtosis(xs: list[float]) -> float:
    """Excess kurtosis (0 for a normal distribution), bias-corrected."""
    n = len(xs)
    if n < 4:
        return float("nan")
    m, s = mean(xs), stdev(xs)
    if s == 0:
        return 0.0
    a = n * (n + 1) / ((n - 1) * (n - 2) * (n - 3)) * math.fsum(((x - m) / s) ** 4 for x in xs)
    return a - 3 * (n - 1) ** 2 / ((n - 2) * (n - 3))


def describe(xs: list[float]) -> dict:
    q1, q3 = quantile(xs, 0.25), quantile(xs, 0.75)
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return {"n": len(xs), "mean": mean(xs), "std": stdev(xs), "min": min(xs), "q1": q1,
            "median": quantile(xs, 0.5), "q3": q3, "max": max(xs), "skew": skewness(xs),
            "kurtosis": kurtosis(xs), "outliers": sum(1 for x in xs if x < lo or x > hi)}


def pearson(xs: list[float], ys: list[float]) -> float:
    mx, my = mean(xs), mean(ys)
    sxy = math.fsum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = math.fsum((x - mx) ** 2 for x in xs)
    syy = math.fsum((y - my) ** 2 for y in ys)
    if sxx == 0 or syy == 0:
        return float("nan")
    return sxy / math.sqrt(sxx * syy)


# ------------------------------------------------------------------------------------------- distributions
def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta function (modified Lentz)."""
    tiny, eps = 1e-300, 3e-16
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lbeta) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbeta) * _betacf(b, a, 1 - x) / b


def t_sf2(t: float, df: float) -> float:
    """Two-sided p-value of Student's t."""
    if math.isnan(t):
        return float("nan")
    return betainc(df / 2, 0.5, df / (df + t * t))


def f_sf(f: float, d1: float, d2: float) -> float:
    """Upper-tail p-value of the F distribution."""
    if f <= 0:
        return 1.0
    return betainc(d2 / 2, d1 / 2, d2 / (d2 + d1 * f))


def corr_pvalue(r: float, n: int) -> float:
    if n < 3 or math.isnan(r) or abs(r) >= 1:
        return 0.0 if abs(r) >= 1 else float("nan")
    t = r * math.sqrt((n - 2) / (1 - r * r))
    return t_sf2(t, n - 2)


# ---------------------------------------------------------------------------------------------- regression
def _invert(a: list[list[float]]) -> list[list[float]]:
    """Gauss-Jordan with partial pivoting. Raises ValueError for a singular matrix."""
    n = len(a)
    m = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-12:
            raise ValueError("predictors are collinear (singular X'X)")
        m[col], m[piv] = m[piv], m[col]
        p = m[col][col]
        m[col] = [v / p for v in m[col]]
        for r in range(n):
            if r != col and m[r][col]:
                f = m[r][col]
                m[r] = [rv - f * cv for rv, cv in zip(m[r], m[col])]
    return [row[n:] for row in m]


@dataclass
class OLSResult:
    names: list[str]
    coef: list[float]
    se: list[float]
    t: list[float]
    p: list[float]
    r2: float
    adj_r2: float
    f: float
    f_p: float
    n: int
    k: int
    residuals: list[float] = field(repr=False)
    fitted: list[float] = field(repr=False)
    durbin_watson: float = float("nan")

    def predict(self, row: list[float]) -> float:
        return self.coef[0] + math.fsum(c * x for c, x in zip(self.coef[1:], row))


def ols(y: list[float], xs: list[list[float]], names: list[str]) -> OLSResult:
    """y = b0 + b1*x1 + ... ; xs is a list of predictor columns."""
    n, k = len(y), len(xs)
    if n <= k + 1:
        raise ValueError(f"need more rows ({n}) than coefficients ({k + 1})")
    rows = [[1.0] + [col[i] for col in xs] for i in range(n)]
    p = k + 1
    xtx = [[math.fsum(r[a] * r[b] for r in rows) for b in range(p)] for a in range(p)]
    xty = [math.fsum(r[a] * yi for r, yi in zip(rows, y)) for a in range(p)]
    inv = _invert(xtx)
    beta = [math.fsum(inv[a][b] * xty[b] for b in range(p)) for a in range(p)]
    fitted = [math.fsum(b * v for b, v in zip(beta, r)) for r in rows]
    resid = [yi - fi for yi, fi in zip(y, fitted)]
    sse = math.fsum(e * e for e in resid)
    my = mean(y)
    sst = math.fsum((yi - my) ** 2 for yi in y)
    dof = n - p
    sigma2 = sse / dof
    se = [math.sqrt(max(sigma2 * inv[i][i], 0.0)) for i in range(p)]
    t = [b / s if s > 0 else float("inf") for b, s in zip(beta, se)]
    pv = [t_sf2(ti, dof) if math.isfinite(ti) else 0.0 for ti in t]
    r2 = 1 - sse / sst if sst > 0 else float("nan")
    adj = 1 - (1 - r2) * (n - 1) / dof if sst > 0 else float("nan")
    f = ((sst - sse) / k) / sigma2 if k and sigma2 > 0 else float("nan")
    dw = math.fsum((resid[i] - resid[i - 1]) ** 2 for i in range(1, n)) / sse if sse > 0 else float("nan")
    return OLSResult(["(intercept)"] + list(names), beta, se, t, pv, r2, adj, f,
                     f_sf(f, k, dof) if k and math.isfinite(f) else float("nan"), n, k, resid, fitted, dw)
