# Lab 5 – Data analysis, statistical visualization and classification: results

Project: Global Health – Tuberculosis Burden (FastAPI + SQLAlchemy + PostgreSQL).
Branch with the work: `lab5`.

## Task 5.1 – Plan of the analyses

The plan was checked and approved on 2026-12-16, before any code was written. Both analyses use
only the indicators already in this project's database (lab 2): there is no life expectancy here,
so the analyses are about tuberculosis.

| Code | Indicator | Source |
|---|---|---|
| `MDG_0000000020` | Tuberculosis incidence (per 100 000 population), 2000–2024, 194 countries | WHO |
| `SH.TBS.CURE.ZS` | Tuberculosis treatment success rate (% of new cases) | World Bank |
| `SH.DYN.AIDS.ZS` | Prevalence of HIV (% of population ages 15–49) | World Bank |
| `SH.XPD.CHEX.GD.ZS` | Current health expenditure (% of GDP) | World Bank |
| `NY.GDP.PCAP.CD` | GDP per capita (current US$) | World Bank |

All values are both sexes (`BTSX`); the regional and world aggregates are left out, because only
rows that join the `country` table are used.

### Analysis 1 – Statistical: trend over time

- **Question.** How fast did tuberculosis incidence fall in each country?
- **Indicator.** TB incidence, `MDG_0000000020` (per 100 000 population).
- **Unit of analysis and years.** One country, with its yearly values from 2000 to 2023. The same
  fit is repeated with the last year set to 2019, to see whether the COVID-19 years changed the
  slope. The page lets the reader choose the countries (by default Romania, Moldova, Ukraine,
  Poland and France, the same set as in lab 4) and the first and last year.
- **Method.** Ordinary least squares (OLS) per country with statsmodels:
  `incidence = intercept + slope × year`. The slope is the average change per year, in cases per
  100 000 per year, with its 95% confidence interval and p-value. Countries with fewer than 3 years
  of data are not fitted and are listed as skipped.
- **What a result would mean.** A negative slope whose 95% interval does not contain 0 is a clear
  decline; an interval that contains 0 means the data do not show a clear trend. Comparing the fit
  to 2019 with the fit to 2023 shows whether the pandemic years bent the line.

### Analysis 2 – Machine learning: classification

- **Question.** From a country's indicators in 2000–2004, can we tell whether its TB incidence
  fell by at least 30% by 2015–2019?
- **Case (one row).** A country. The same country is never in the training and the test data at
  once.
- **Target y.** With `start` = mean TB incidence over 2000–2004 and `end` = mean over 2015–2019,
  y = 1 if `(end − start) / start <= −0.30`, else 0. On the current data 190 countries have both
  periods and 100 of them fell by at least 30%, so the two classes are almost balanced. The 30%
  is a setting of the evaluation (default 30).
- **Features X.** Means over 2000–2004 only: TB treatment success rate, HIV prevalence, health
  expenditure (% of GDP) and log10 of GDP per capita.
- **Why nothing from the future leaks in.** Every feature is measured in the start period,
  2000–2004, before the end period that defines the target. Start TB incidence is **not** a feature:
  the target is computed from it, so using it would give the model part of the answer.
- **Missing values.** Countries without the target (no TB incidence in one of the periods) are
  dropped. Countries with some missing features are kept; the imputer inside the scikit-learn
  pipeline fills them, after the split, so the test countries never influence the imputed values.
- **Baseline.** `DummyClassifier(strategy="most_frequent")`: always predicts the larger class.
  A model is only useful if it clearly beats it.
- **Algorithms.** k-nearest neighbours (KNN: k, vote weighting, distance) and the support vector
  machine (SVM: C, kernel, gamma). Each algorithm describes its parameters once on the server; the
  page builds its inputs from these descriptions.
- **Validation.** Hold-out (one stratified train/test split) and leave-one-out.
- **Output.** The confusion matrix and its metrics: sensitivity, specificity, precision (PPV),
  NPV and accuracy, compared with the baseline.
- **What a result would mean.** If KNN or SVM has clearly higher sensitivity and accuracy than the
  baseline under leave-one-out, the start indicators carry information about which countries went
  on to cut TB incidence. It would still not show that these indicators cause the fall.
