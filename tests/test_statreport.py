import math
import tempfile
import unittest
from pathlib import Path

from statreport import stats
from statreport.__main__ import main
from statreport.data import load
from statreport.report import anova, build

EX = Path(__file__).resolve().parent.parent / "examples" / "houses.csv"


class Distributions(unittest.TestCase):
    # reference values from standard t / F tables (scipy.stats gives the same)
    def test_t_two_sided(self):
        self.assertAlmostEqual(stats.t_sf2(2.0, 10), 0.073388, places=5)
        self.assertAlmostEqual(stats.t_sf2(-2.228, 10), 0.05, places=3)
        self.assertAlmostEqual(stats.t_sf2(0.0, 5), 1.0, places=12)

    def test_f_upper_tail(self):
        self.assertAlmostEqual(stats.f_sf(3.49, 2, 20), 0.05, places=3)
        self.assertAlmostEqual(stats.f_sf(4.35, 1, 20), 0.05, places=3)

    def test_betainc_symmetry(self):
        for a, b, x in [(2, 3, 0.3), (0.5, 4, 0.9), (10, 10, 0.5)]:
            self.assertAlmostEqual(stats.betainc(a, b, x), 1 - stats.betainc(b, a, 1 - x), places=12)


class Descriptive(unittest.TestCase):
    def test_describe(self):
        d = stats.describe([1, 2, 3, 4, 100])
        self.assertEqual((d["n"], d["median"], d["q1"], d["q3"]), (5, 3, 2, 4))
        self.assertEqual(d["outliers"], 1)
        self.assertAlmostEqual(d["mean"], 22.0)

    def test_pearson(self):
        self.assertAlmostEqual(stats.pearson([1, 2, 3, 4], [2, 4, 6, 8]), 1.0)
        self.assertAlmostEqual(stats.pearson([1, 2, 3, 4], [8, 6, 4, 2]), -1.0)
        self.assertTrue(math.isnan(stats.pearson([1, 1, 1], [1, 2, 3])))

    def test_skew_and_kurtosis_of_symmetric_data(self):
        xs = [-3, -2, -1, 0, 1, 2, 3]
        self.assertAlmostEqual(stats.skewness(xs), 0.0)
        self.assertLess(stats.kurtosis(xs), 0)                   # flatter than normal


class Regression(unittest.TestCase):
    def test_exact_fit(self):
        x1, x2 = [1, 2, 3, 4, 5, 6], [2, 1, 4, 3, 6, 5]
        y = [3 + 2 * a - 0.5 * b for a, b in zip(x1, x2)]
        r = stats.ols(y, [x1, x2], ["x1", "x2"])
        for got, want in zip(r.coef, [3, 2, -0.5]):
            self.assertAlmostEqual(got, want, places=9)
        self.assertAlmostEqual(r.r2, 1.0)

    def test_simple_regression_matches_textbook(self):
        # x = 1..5, y = 2,4,5,4,5 -> slope 0.6, intercept 2.2, R^2 0.6, se(slope) = sqrt(0.08/...)
        r = stats.ols([2, 4, 5, 4, 5], [[1, 2, 3, 4, 5]], ["x"])
        self.assertAlmostEqual(r.coef[0], 2.2)
        self.assertAlmostEqual(r.coef[1], 0.6)
        self.assertAlmostEqual(r.r2, 0.6)
        self.assertAlmostEqual(r.se[1], math.sqrt((2.4 / 3) / 10))
        self.assertAlmostEqual(r.predict([6]), 5.8)

    def test_collinear_predictors_are_reported(self):
        with self.assertRaisesRegex(ValueError, "collinear"):
            stats.ols([1, 2, 3, 4], [[1, 2, 3, 4], [2, 4, 6, 8]], ["a", "b"])


class Data(unittest.TestCase):
    def test_types_missing_and_formats(self):
        ds = load("a;b;c\n1,234.5;x;12%\nNA;y;50%\n3;x;\n")
        self.assertEqual(ds.columns["a"].kind, "numeric")
        self.assertEqual(ds.columns["a"].values, [1234.5, None, 3.0])
        self.assertEqual(ds.columns["b"].kind, "categorical")
        self.assertEqual(ds.columns["c"].values, [0.12, 0.5, None])
        self.assertEqual(ds.complete_rows(["a", "c"]), [[1234.5, 0.12]])

    def test_duplicate_headers(self):
        ds = load("x,x,y\n1,2,3\n4,5,6\n")
        self.assertEqual(list(ds.columns), ["x", "x_2", "y"])


class EndToEnd(unittest.TestCase):
    def test_example_recovers_known_effects(self):
        rep = build(load(EX), target="price_k")
        md = rep.markdown()
        self.assertIn("## Regression", md)
        self.assertIn("One-way ANOVA of **price_k** by **district**", md)
        ds = load(EX)
        rows = ds.complete_rows(["price_k", "area_m2", "rooms", "age_years"])
        r = stats.ols([r[0] for r in rows], [[r[i] for r in rows] for i in (1, 2, 3)], ["a", "r", "g"])
        self.assertAlmostEqual(r.coef[1], 1.9, delta=0.2)        # data were generated with 1.9 * area
        self.assertAlmostEqual(r.coef[3], -0.8, delta=0.3)       # and -0.8 * age
        self.assertLess(anova(ds, "district", "price_k")["p"], 0.05)

    def test_cli_writes_html(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "r.html"
            self.assertEqual(main([str(EX), "-t", "price_k", "-o", str(out)]), 0)
            text = out.read_text()
            self.assertTrue(text.startswith("<!doctype html>"))
            self.assertIn("<svg", text)

    def test_cli_bad_target(self):
        self.assertEqual(main([str(EX), "-t", "district"]), 2)


if __name__ == "__main__":
    unittest.main()
