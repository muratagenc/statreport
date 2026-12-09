# statreport

[![tests](https://github.com/muratagenc/statreport/actions/workflows/tests.yml/badge.svg)](https://github.com/muratagenc/statreport/actions/workflows/tests.yml)

A statistical report from a CSV file, in one command, with **no dependencies** (Python standard library only).

- Column types and missing values detected automatically (`1,234.5`, `12%`, `NA` are understood)
- Descriptive statistics: quartiles, skewness, excess kurtosis, 1.5 IQR outliers, histograms
- Pearson correlation matrix with significance levels
- One-way ANOVA (with eta squared) of the target across each categorical column
- Multiple linear regression (OLS): coefficients, standard errors, t and p values, R², F test, Durbin-Watson,
  actual-vs-fitted and residual plots
- Output as Markdown or a self-contained HTML page with inline SVG charts

## Use

```bash
pip install .
statreport examples/houses.csv --target price_k -o report.html
```

Sample output: [`examples/houses_report.md`](examples/houses_report.md). The sample data is synthetic, generated with
known effects (1.9 per m², -0.8 per year of age) so you can check that the regression recovers them.

## Notes on the method

p-values come from the regularized incomplete beta function (continued fraction), tested against standard t and F
table values. The regression solves the normal equations with partial pivoting and reports collinear predictors as an
error. It is meant for reporting on small and medium datasets; for ill-conditioned problems use a QR-based library.
Rows with a missing value in the variables used are dropped (listwise); correlations use pairwise complete rows.

## Tests

```bash
python -m unittest discover -s tests -t .
```

Built with AI assistance. MIT license.
