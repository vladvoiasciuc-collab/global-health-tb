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
  is a setting of the evaluation (default 30). *(Note added after the run: the dataset has 189
  countries, 100 positive. Monaco has a 2000–2004 mean of 0, so its relative change cannot be
  computed and it has no target.)*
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

---

## Task 5.2 – Backend of the trend analysis

| Layer | File | What it does |
|---|---|---|
| Data access | `app/repositories/analysis_repository.py` | `yearly_values()`: the yearly both-sexes values of one indicator for some countries, ordered by country name and year; `find_indicator()` |
| Domain | `app/domain.py` | `TrendQuery`, `YearValue`, `SlopeEstimate` (slope, 95% CI, p-value), `CountryTrend`, `Trends` |
| Service | `app/services/analysis_service.py` | `AnalysisService.trends()`: one OLS line per country with `statsmodels.formula.api.ols("value ~ year")`; countries with fewer than 3 years are listed in `skipped`; `InvalidQueryError` for reversed years, fewer than 3 years, no country or more than 8 |
| Errors | `app/errors.py`, `app/controllers/api/errors.py` | the domain errors, and their mapping to 404 (unknown indicator or algorithm) and 422 (query that cannot be answered) |
| REST API | `app/controllers/api/analysis_api.py`, `schemas.py`, `figures.py` | `GET /api/analysis/trends?indicator=MDG_0000000020&country=ROU&country=FRA&first_year=2000&last_year=2023`; the DTO `TrendsResponse` and the Plotly figure `trend_lines()` (points + dashed fitted line per country, in the site's orange/gray palette) |

Tests: `tests/test_analysis_service.py` (fake repository; lines whose slope is known in advance:
a perfect line of −5 per year, a line of −0.4 with a small symmetric wiggle, an up-down series with no
trend, a series that falls until 2019 and jumps afterwards), `tests/test_analysis_repository.py`
(PostgreSQL, throwaway schema) and `tests/test_analysis_api.py` (JSON shape, figure, 200/404/422).

## Task 5.3 – Frontend of the trend analysis

New page **Analysis** (`/analysis`, link in the top bar), rendered in the browser like the lab 4 page:
`analysis-page.js` (controller), `analysis-model.js` (defaults, table rows, plain-language sentences;
no DOM), `analysis-view.js` (form, table, Plotly, never `innerHTML`) and `fetchTrends()` in
`api-client.js`. The form chooses the indicator (TB incidence by default), the first and last year,
and up to 8 countries (Romania, Moldova, Ukraine, Poland and France by default); the button
**Fit up to 2019** repeats the fit without the COVID-19 years. Under the result, "What the result
says" gives one sentence per country, and "How to read each number" explains n, the slope, the 95%
interval, the p-value, R² and the reading, with the cautions. Test: `tests/test_analysis_page_controller.py`.

## Task 5.4 – Machine learning

| Layer | File | What it does |
|---|---|---|
| Machine learning | `app/ml/algorithms.py` | the baseline (`DummyClassifier`), KNN (`n_neighbors` 1–50, `weights`, `metric`) and SVM (`C` 0.001–1000, `kernel` linear/rbf, `gamma`), each with the description of its parameters (`ParameterSpec`: kind, default, range, choices, help); the pipeline imputer → scaler → model |
| Machine learning | `app/ml/metrics.py` | the confusion matrix (`labels=[0, 1]`) and sensitivity, specificity, precision, NPV, accuracy; `None` instead of a division by zero |
| Data access | `AnalysisRepository.country_means()` | the mean of each indicator per country over a period, computed in PostgreSQL |
| Service | `app/services/classification_service.py` | the dataset (features from 2000–2004 only, target from the TB incidence of both periods, no imputation before the split) and the evaluation by hold-out or leave-one-out |
| REST API | `app/controllers/api/ml_api.py` | `GET /api/ml/algorithms` (the parameter descriptions), `POST /api/ml/classification/evaluations` (404 unknown algorithm, 422 invalid settings) |
| Page | `/classification` | inputs built from the descriptions, validation (hold-out with test size, random state, stratify; or leave-one-out), threshold, imputer, scaling, features; the confusion matrix, the metrics with the question each answers, a comparison with the baseline, the prediction per country, and the runs of the visit with a Plotly bar chart |

Tests: `tests/synthetic_countries.py` (180 synthetic countries in which the fall of TB depends on
treatment success and HIV, with missing values), `tests/test_ml_algorithms.py`,
`tests/test_ml_metrics.py`, `tests/test_classification_service.py` (target, no leakage, baseline,
models beat the baseline on synthetic data, LOO and hold-out sizes, invalid requests),
`tests/test_ml_api.py` and `tests/test_classification_page_controller.py`.

---

## Task 5.5 – Results on the real data and interpretation

All numbers below come from the application running on 2026-12-16 on the local PostgreSQL 17
database (lab 2 import: 217 countries, 5 indicators, 22,747 observations). The screenshots are
captures of the running application (`uvicorn app.main:app`) in Chrome. They were exported with the
browser's print-to-PDF and converted to PNG, so the whole page fits in one image; the print style
shows the buttons in pale colours, while the live page shows them in orange.

### Analysis 1 – Trend of TB incidence, 2000–2023 and 2000–2019

![Trends 2000–2023](img/lab5_trends_2023.png)

![Trends 2000–2019](img/lab5_trends_2019.png)

Slope = change of TB incidence per year, in cases per 100 000 population per year.

| Country | Years | Slope 2000–2023 | 95% CI | p-value | R² | Slope 2000–2019 | 95% CI | R² |
|---|---|---|---|---|---|---|---|---|
| France | 24 / 20 | −0.17 | −0.21 to −0.14 | < 0.001 | 0.81 | −0.18 | −0.23 to −0.13 | 0.74 |
| Moldova | 24 / 20 | −0.89 | −2.09 to +0.31 | 0.139 | 0.10 | +0.54 | −0.86 to +1.93 | 0.03 |
| Poland | 24 / 20 | −0.79 | −0.88 to −0.70 | < 0.001 | 0.94 | −0.74 | −0.84 to −0.64 | 0.93 |
| Romania | 24 / 20 | −7.25 | −7.95 to −6.56 | < 0.001 | 0.96 | −8.08 | −8.87 to −7.29 | 0.96 |
| Ukraine | 23 / 19 | −3.03 | −3.32 to −2.73 | < 0.001 | 0.96 | −3.43 | −3.50 to −3.37 | 1.00 |

**What the numbers say.** Romania had by far the fastest fall: about 7.3 fewer cases per 100 000 every
year, from about 212 on the fitted line in 2000 to about 45 in 2023. Ukraine fell by about 3 per year,
Poland by 0.8 and France by 0.17 per year; France and Poland started low, so their absolute slope is
small even though the relative fall is large (France from about 11 to 7 per 100 000). For these four
countries the whole 95% interval is below 0 and p < 0.001: the decline is clear. Moldova is the
exception: its incidence rose from 70 (2000) to a peak of 133 (2013) and only then fell to 71 (2023).
A straight line through a rise and a fall is almost flat (R² = 0.10) and its interval contains 0, so
the method says "no clear trend". The method is right about the line, but the line is the wrong
model for Moldova.

**2019 against 2023.** Stopping at 2019 makes the decline of Romania (−8.08 against −7.25) and
Ukraine (−3.43 against −3.03) steeper: the 2020–2023 values lie above the pre-pandemic line, as
expected if the pandemic slowed TB control. For Romania the two intervals (−8.87 to −7.29 and −7.95 to
−6.56) overlap only a little. For France and Poland the slopes barely change. Across all 194 countries
with data, 152 have a clear decline up to 2023, 13 a clear rise and 29 no clear trend (148 / 14 / 32
up to 2019).

**How sure.** The 95% intervals and p-values are those of OLS. They assume independent errors.
Yearly values of one country are not independent (a high year is followed by a high year), so the
real uncertainty is larger than the intervals show. The "clear" calls are only safe where the
interval is far from 0, which is the case for Romania, Ukraine, Poland and France.

**Limits.** WHO TB incidence is a modelled estimate, not a count of every case. Some series are
smoothed or even constant (Nigeria and Bangladesh have exactly the same value, 219 and 221, in all 24
years), so a flat line may reflect the model, not the epidemic. The service reports such a series as slope
0, interval 0 to 0, p = 1, R² = 0: OLS would divide by zero and give NaN there. Missing years are just left out
(Ukraine has 23 of 24). A straight line hides breaks (Moldova, 2020–2021). The trend says nothing
about why incidence fell: treatment, HIV, wealth and migration all change at the same time
(confounding).

### Analysis 2 – Classification: did TB incidence fall by at least 30%?

![Classification result](img/lab5_classification_result.png)

![Runs of the visit](img/lab5_classification_runs.png)

Dataset: 189 countries with TB incidence in both periods, 100 positive (fell by at least 30%) and 89
negative. Missing features (imputed inside the pipeline): HIV prevalence 43 countries, treatment
success 7, health expenditure 6, GDP 0. All four features, threshold 30%, scaling on, median imputer.
Each run differs from the previous one in one setting:

| Run | Setting changed | Validation | TP | FN | TN | FP | Sensitivity | Specificity | Precision | NPV | Accuracy |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | baseline (most frequent) | LOO | 100 | 0 | 0 | 89 | 1.000 | 0.000 | 0.529 | — | 0.529 |
| 2 | algorithm → KNN, k = 5 | LOO | 55 | 45 | 37 | 52 | 0.550 | 0.416 | 0.514 | 0.451 | 0.487 |
| 3 | k: 5 → 15 | LOO | 68 | 32 | 36 | 53 | 0.680 | 0.404 | 0.562 | 0.529 | 0.550 |
| 4 | algorithm → SVM (rbf, C = 1, gamma = 0.1) | LOO | 79 | 21 | 28 | 61 | 0.790 | 0.315 | 0.564 | 0.571 | 0.566 |
| 5 | C: 1 → 10 | LOO | 73 | 27 | 37 | 52 | 0.730 | 0.416 | 0.584 | 0.578 | 0.582 |
| 6 | validation: LOO → hold-out (20%, random state 42, stratified) | hold-out, 38 countries | 18 | 2 | 3 | 15 | 0.900 | 0.167 | 0.545 | 0.600 | 0.553 |

**What the numbers say.** The baseline always predicts "fell by 30%", the larger class. Its accuracy
is the share of that class, 0.529, with sensitivity 1 and specificity 0. KNN with k = 5 is *worse*
than the baseline (0.487). With k = 15 it reaches 0.550, which is 4 countries more than the baseline
out of 189. The SVM does a little better: 0.566 with C = 1 and 0.582 with C = 10, which is 10 countries
more than the baseline. Most of what the models gain is specificity: they leave out about 30–42% of
the countries that did not fall, which the baseline never does. They pay for it with sensitivity.

**How sure.** Leave-one-out uses every country once as a test case, so runs 1–5 are comparable and
do not depend on a random split. Still, the differences are small. With 189 countries, one country is
0.005 of accuracy. A one-sided binomial test (computed with SciPy outside the application) of the correct predictions against the baseline rate
(0.529) gives p = 0.31 for KNN k = 15 (104 correct), p = 0.17 for SVM C = 1 (107) and p = 0.08 for
SVM C = 10 (110). None of them is below 0.05, so even the best run is not clearly better than the
baseline. Choosing k = 15 or C = 10 because they scored best under
leave-one-out also makes those two scores slightly optimistic (nested cross-validation, the optional
extension, would fix this). The hold-out run 6 tests on only 38 countries: one country more or less is
0.026 of accuracy, and another random state would give another number.

**Interpretation.** The start indicators (treatment success, HIV prevalence, health expenditure and
GDP per capita in 2000–2004) carry only a weak signal about which countries went on to cut TB
incidence by 30%. The models beat the baseline by a few percentage points at best. The fall of TB
seems to depend on things these four numbers do not capture: national TB programmes, the starting
level of the epidemic, drug resistance, conflict and migration. It also depends on how WHO models
incidence.

**Limits.** There are few cases (189 countries) and 4 features. HIV prevalence is missing for 43
countries, and the imputed median hides that. All the indicators are modelled or reported estimates
of unequal quality. Even a good model would show association, not cause: richer countries with
better treatment differ in many other ways (confounding). The 30% threshold is arbitrary: a country
that fell by 29% counts as "did not fall".
