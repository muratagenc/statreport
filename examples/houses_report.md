# Statistical report: houses.csv

## Overview

240 rows, 5 columns (4 numeric, 1 categorical).

| column | type | values | missing | missing % |
|---|---|---|---|---|
| area_m2 | numeric | 240 | 0 | 0.0% |
| rooms | numeric | 240 | 0 | 0.0% |
| age_years | numeric | 240 | 0 | 0.0% |
| district | categorical | 240 | 0 | 0.0% |
| price_k | numeric | 236 | 4 | 1.7% |

## Numeric columns

| column | n | mean | std | min | Q1 | median | Q3 | max | skew | ex. kurtosis | outliers (1.5 IQR) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| area_m2 | 240 | 136.1 | 51.83 | 45.6 | 90.92 | 137.9 | 181.1 | 220 | -0.055 | -1.208 | 0 |
| rooms | 240 | 3.892 | 1.658 | 1 | 3 | 4 | 5 | 8 | 0.0739 | -0.7635 | 0 |
| age_years | 240 | 30.5 | 17.04 | 1 | 15.75 | 30 | 45 | 59 | -0.0504 | -1.208 | 0 |
| price_k | 236 | 319.8 | 113.8 | 87.8 | 232 | 313.4 | 422 | 576.1 | 0.0072 | -0.9482 | 0 |

## Correlations

|  | area_m2 | rooms | age_years | price_k |
|---|---|---|---|---|
| area_m2 | 1 | 0.877*** | -0.003 | 0.958*** |
| rooms | 0.877*** | 1 | -0.012 | 0.865*** |
| age_years | -0.003 | -0.012 | 1 | -0.115 |
| price_k | 0.958*** | 0.865*** | -0.115 | 1 |

_Pearson r; * p<0.05, ** p<0.01, *** p<0.001 (pairwise complete rows)._

- **area_m2** and **rooms** are strongly correlated (r = 0.88, n = 240).
- **area_m2** and **price_k** are strongly correlated (r = 0.96, n = 236).
- **price_k** and **rooms** are strongly correlated (r = 0.86, n = 236).

## Categories: district

| district | count | share |
|---|---|---|
| north | 65 | 27.1% |
| south | 62 | 25.8% |
| center | 57 | 23.8% |
| east | 56 | 23.3% |

One-way ANOVA of **price_k** by **district**: F(3, 232) = 3.696, p 0.013, eta² = 0.046.

## Regression

Linear regression of **price_k** on area_m2, rooms, age_years using 236 complete rows.

R² = 0.934, adjusted R² = 0.933, F(3, 232) = 1094, p < 0.001. Durbin–Watson = 2.2 (no strong autocorrelation).

Significant predictors (p < 0.05): area_m2, rooms, age_years.

| term | coefficient | std. error | t | p |
|---|---|---|---|---|
| (intercept) | 57.94 | 6.362 | 9.11 | < 0.001 *** |
| area_m2 | 1.905 | 0.077 | 24.7 | < 0.001 *** |
| rooms | 6.911 | 2.404 | 2.88 | 0.004 ** |
| age_years | -0.7982 | 0.1122 | -7.11 | < 0.001 *** |
