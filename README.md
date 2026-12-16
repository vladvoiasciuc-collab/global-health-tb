# Global Health – Tuberculosis Burden

ETL pipeline that loads World Bank and WHO indicators into PostgreSQL for analysis of tuberculosis and related health/economic data.

## Architecture

![Architecture diagram](architecture_diagram.jpg)

## Database

- PostgreSQL 18
- Tables: `country`, `source`, `indicator`, `observation`, `import_log`
- Natural key on `observation`: `(country_iso3, indicator_id, year, sex)`
- Outlier flag: `is_outlier` (IQR method)

## Indicators

| Code | Name | Source |
|------|------|--------|
| SH.XPD.CHEX.GD.ZS | Current health expenditure (% of GDP) | World Bank |
| NY.GDP.PCAP.CD | GDP per capita (current US$) | World Bank |
| SH.DYN.AIDS.ZS | Prevalence of HIV (% of population ages 15-49) | World Bank |
| SH.TBS.CURE.ZS | Tuberculosis treatment success rate | World Bank |
| MDG_0000000020 | Tuberculosis incidence (per 100,000 population) | WHO |

## Lab 2 – Data Cleaning & Idempotent Load

### Outlier detection (IQR)

Outliers are flagged with the interquartile range method (Q1 - 1.5×IQR to Q3 + 1.5×IQR) and stored in `is_outlier`. They are not dropped.

Results after import:

| Indicator | Total rows | Outliers |
|-----------|------------|----------|
| MDG_0000000020 | 4713 | 375 |
| NY.GDP.PCAP.CD | 5242 | 423 |
| SH.DYN.AIDS.ZS | 3768 | 451 |
| SH.TBS.CURE.ZS | 4462 | 217 |
| SH.XPD.CHEX.GD.ZS | 4562 | 69 |

### Idempotent re-import

Re-running the import scripts does not create duplicate rows. The load uses `ON CONFLICT DO UPDATE` on the natural key.

Total observations after re-import: **22747**

## Screenshots

### pgAdmin – database tree
![pgAdmin tree](screenshots/pgadmin_tree.png)

### PostgreSQL version
![SELECT version](screenshots/select_version.png)

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m app.create_tables
python -m etl.import_worldbank
python -m etl.import_who
```

## Project structure

```
app/
  models.py
  database.py
  create_tables.py
etl/
  clean.py
  load.py
  import_worldbank.py
  import_who.py
```


## Lab 4 – REST API and client-side rendering

Two pages share the same services and repositories:

- `/` – **Observations**, rendered on the server with Jinja2 (lab 3)
- `/period-averages` – **Averages per period**, rendered in the browser: JavaScript in
  `app/static/js/` asks the REST API for JSON and draws a table and a Chart.js line chart

REST API (JSON, read-only), documented at `/api/docs` (OpenAPI at `/api/openapi.json`):

| Request | Answer |
|---|---|
| `GET /api/regions` | region names |
| `GET /api/countries?region=…` | countries (iso3, name), all or of one region |
| `GET /api/indicators` | indicators (code, name) |
| `GET /api/indicators/{code}/period-averages?country=ROU&country=FRA&first_year=2000&last_year=2023&period_years=5` | average per country and period (both sexes, 2 decimals, `null` where there is no data); 404 for an unknown indicator, 422 for an invalid query |

Run it:

```bash
uvicorn app.main:app --reload
# http://127.0.0.1:8000/period-averages  and  http://127.0.0.1:8000/api/docs
python -m pytest
```

The database tests use a temporary schema in the PostgreSQL database from `TEST_DATABASE_URL`
or `DATABASE_URL`, and are skipped when it is not reachable. Results, example requests and
screenshots: [docs/lab4_results.md](docs/lab4_results.md). AI prompts:
[docs/prompts/lab4.md](docs/prompts/lab4.md).


## Lab 5 – Data analysis and classification

Two new pages, rendered in the browser from the REST API (new packages in `requirements.txt`:
scipy, statsmodels, plotly, scikit-learn):

- `/analysis` – **trend over time**: an OLS line per country (statsmodels) of TB incidence, with the
  slope per year, its 95% confidence interval, p-value and R², a Plotly figure built on the server,
  and a plain-language explanation of each number; the fit can be stopped at 2019 to compare with
  the COVID-19 years
- `/classification` – **did TB incidence fall by at least 30% between 2000–2004 and 2015–2019?**
  From start-period treatment success, HIV prevalence, health expenditure and log10 GDP per capita:
  baseline, KNN and SVM, inputs built from the parameter descriptions, hold-out or leave-one-out,
  confusion matrix and metrics, and a comparison of the runs of the visit

| Request | Answer |
|---|---|
| `GET /api/analysis/trends?indicator=MDG_0000000020&country=ROU&country=FRA&first_year=2000&last_year=2023` | slope, 95% CI, p-value and R² per country, skipped countries (< 3 years), Plotly figure; 404 unknown indicator, 422 invalid query |
| `GET /api/ml/algorithms` | the algorithms with the description of their parameters |
| `POST /api/ml/classification/evaluations` | confusion matrix, metrics and predictions of one evaluation; 404 unknown algorithm, 422 invalid settings |

Plan, screenshots and interpretation: [docs/lab5_results.md](docs/lab5_results.md). AI prompts:
[docs/prompts/lab5.md](docs/prompts/lab5.md).
