# Lab 4 – Client-side rendering and REST API: results

Project: Global Health – Tuberculosis Burden (FastAPI + SQLAlchemy + PostgreSQL).
Branch with the work: `lab4`. Every request and answer below was captured on 2026-12-16 from the
running application (`uvicorn app.main:app --reload`) on a local PostgreSQL 17 database loaded
with the repository's ETL scripts (`etl.import_worldbank`, `etl.import_who`): 217 countries,
5 indicators, 22,747 observations (all `BTSX`, both sexes).

> **Note.** The lab PDF lists Task 4.1, Task 4.2 and Task 4.4 among the deliverables, but the
> wording of those tasks is not in the PDF we have. The parts marked **TODO** below are where
> Vlad's answers go once the task statements are known. Nothing in them was made up.

---

## Task 4.1 – Requests, answers and explanations

> **TODO (Task 4.1):** add the task statement and Vlad's explanations here.
> The requests and answers that are already captured are in
> [REST API: real requests and answers](#rest-api-real-requests-and-answers) below and can be
> reused.

## Task 4.2 – Screenshots and comparison

> **TODO (Task 4.2):** add the task statement, Vlad's own screenshots (for example the
> developer tools Network tab with the `fetch` requests, F12 → Network → Fetch/XHR) saved
> under `docs/img/`, and his comparison.
>
> Placeholders for the images:
>
> - `docs/img/lab4_task42_network.png` – TODO: DevTools Network tab while changing a filter
> - `docs/img/lab4_task42_response.png` – TODO: DevTools preview of one JSON response
>
> Screenshots the assistant already took with headless Chrome, and the CSR vs SSR comparison
> from the lab, are in the sections below.

## Task 4.4 – Explanation

> **TODO (Task 4.4):** add the task statement and Vlad's explanation here.

---

## Client-side rendering compared with the server-side rendering of lab 3

The application now has two pages on the same services and repositories:

- **Observations** (`/`, lab 3) is rendered on the server. The controller calls
  `ObservationService`, Jinja2 fills `observations.html`, and every filter change or page
  change is a new request for a complete HTML page.
- **Averages per period** (`/period-averages`, lab 4) is rendered in the browser. The server
  sends an almost empty shell once (`period_averages.html` plus four JavaScript modules). After
  that the browser asks only for JSON from `/api/...` and builds the drop-downs, the table and the
  chart itself. Changing a filter does not reload the page. Only the table and the chart change.

| | Server-side rendering (lab 3, `/`) | Client-side rendering (lab 4, `/period-averages`) |
|---|---|---|
| Where the HTML is built | on the server, with Jinja2 templates | in the browser, with JavaScript (`period-averages-view.js`) |
| What the server sends after each change | a complete HTML page (about 30 KB for the first page of observations) | JSON only (under 1 KB for the averages of five countries) |
| Changing a filter | a form submit, a new request and a new page | a `fetch()` call; only the table and the chart change |
| Without JavaScript | works | shows the empty shell |
| Search engines | see the content directly | need extra work to see the content |
| Other clients of the data | need their own endpoints | use the same REST API (`curl`, notebooks, other apps) |
| Code | one language (Python) | two languages (Python and JavaScript) and a contract, the API, between them |
| Errors | the page shows what the controller rendered | the API answers 404/422 with `{"detail": ...}`; `api-client.js` turns it into `ApiError` and the page shows it in the status line |

Both pages use the same orange and gray layout from `base.html`, and the navigation bar
switches between them.

## REST API: real requests and answers

The OpenAPI description is at `/api/openapi.json` and the interactive documentation at
`/api/docs` (Swagger UI; ReDoc is turned off). Only the JSON routes are documented; the HTML
pages are excluded with `include_in_schema=False`. The schema lists exactly these paths:

```json
["/api/regions", "/api/countries", "/api/indicators",
 "/api/indicators/{indicator_code}/period-averages"]
```

| Request | Answer |
|---|---|
| `GET /api/regions` | region names |
| `GET /api/countries?region=…` | countries `{iso3, name}`, all or of one region, sorted by name |
| `GET /api/indicators` | indicators `{code, name}` |
| `GET /api/indicators/{code}/period-averages?country=ROU&country=FRA&first_year=2000&last_year=2023&period_years=5` | the indicator's average per country for each period (both sexes, rounded to 2 decimals half up, `null` where a country has no data) |

Defaults of the averages endpoint: `first_year=2000`, `last_year=2023`, `period_years=5`,
no countries. A country that is repeated is kept once.

### GET /api/regions → 200

```text
curl -s "http://127.0.0.1:8000/api/regions"
```

```json
["East Asia & Pacific","Europe & Central Asia","Latin America & Caribbean ","Middle East, North Africa, Afghanistan & Pakistan","North America","South Asia","Sub-Saharan Africa "]
```

(Two region names end in a space. That comes from the World Bank country data loaded in lab 2,
not from the API. See [Known issues](#known-issues).)

### GET /api/countries?region=… → 200

```text
curl -s "http://127.0.0.1:8000/api/countries?region=Europe%20%26%20Central%20Asia"
```

58 countries; shortened:

```json
[{"iso3":"ALB","name":"Albania"},{"iso3":"AND","name":"Andorra"},{"iso3":"ARM","name":"Armenia"},
 {"iso3":"AUT","name":"Austria"}, ...
 {"iso3":"GBR","name":"United Kingdom"},{"iso3":"UZB","name":"Uzbekistan"}]
```

Without `region`, `GET /api/countries` answers all 217 countries. The `&` in
"Europe & Central Asia" must be encoded (`%26`), otherwise it would split the query string;
`api-client.js` uses `URLSearchParams` for this.

### GET /api/indicators → 200

```json
[{"code":"SH.XPD.CHEX.GD.ZS","name":"Current health expenditure (% of GDP)"},{"code":"NY.GDP.PCAP.CD","name":"GDP per capita (current US$)"},{"code":"SH.DYN.AIDS.ZS","name":"Prevalence of HIV (% of population ages 15-49)"},{"code":"MDG_0000000020","name":"TB incidence (per 100 000 population)"},{"code":"SH.TBS.CURE.ZS","name":"Tuberculosis treatment success rate"}]
```

### GET /api/indicators/MDG_0000000020/period-averages?country=ROU&country=FRA → 200

```text
curl -s "http://127.0.0.1:8000/api/indicators/MDG_0000000020/period-averages?country=ROU&country=FRA"
```

```json
{
  "indicator": {"code": "MDG_0000000020", "name": "TB incidence (per 100 000 population)", "unit": "per 100 000"},
  "periods": [{"start": 2000, "end": 2004, "label": "2000–2004"},
              {"start": 2005, "end": 2009, "label": "2005–2009"},
              {"start": 2010, "end": 2014, "label": "2010–2014"},
              {"start": 2015, "end": 2019, "label": "2015–2019"},
              {"start": 2020, "end": 2023, "label": "2020–2023"}],
  "series": [
    {"country_iso3": "FRA", "country_name": "France",  "averages": [11.4, 9.98, 8.88, 8.78, 7.7]},
    {"country_iso3": "ROU", "country_name": "Romania", "averages": [205.2, 162.2, 113.2, 83.6, 67.25]}
  ]
}
```

The periods are listed once, and every series has exactly one value per period, in the same
order. The last period is shorter (2020–2023). The averages are JSON numbers, not strings,
because the DTO turns the `Decimal` into a `float`.

### Missing data → null

```text
curl -s "http://127.0.0.1:8000/api/indicators/SH.TBS.CURE.ZS/period-averages?country=FRA&country=POL&country=UKR&first_year=2000&last_year=2023&period_years=5"
```

```json
{
  "indicator": {"code": "SH.TBS.CURE.ZS", "name": "Tuberculosis treatment success rate", "unit": "% of new cases"},
  "periods": [{"start": 2000, "end": 2004, "label": "2000–2004"}, {"start": 2005, "end": 2009, "label": "2005–2009"},
              {"start": 2010, "end": 2014, "label": "2010–2014"}, {"start": 2015, "end": 2019, "label": "2015–2019"},
              {"start": 2020, "end": 2023, "label": "2020–2023"}],
  "series": [
    {"country_iso3": "FRA", "country_name": "France",  "averages": [null, null, null, 25.25, 32.75]},
    {"country_iso3": "POL", "country_name": "Poland",  "averages": [71.6, 75.2, 61.2, 53.5, null]},
    {"country_iso3": "UKR", "country_name": "Ukraine", "averages": [null, 68, 70, 76.6, 76.5]}
  ]
}
```

The table shows these values as "—", and the chart leaves a gap (`spanGaps: false`).

### Other period length → 200

```text
curl -s "http://127.0.0.1:8000/api/indicators/MDG_0000000020/period-averages?country=ROU&country=MDA&first_year=2015&last_year=2023&period_years=3"
```

```json
{
  "indicator": {"code": "MDG_0000000020", "name": "TB incidence (per 100 000 population)", "unit": "per 100 000"},
  "periods": [{"start": 2015, "end": 2017, "label": "2015–2017"},
              {"start": 2018, "end": 2020, "label": "2018–2020"},
              {"start": 2021, "end": 2023, "label": "2021–2023"}],
  "series": [
    {"country_iso3": "MDA", "country_name": "Moldova", "averages": [109.33, 91.33, 75.33]},
    {"country_iso3": "ROU", "country_name": "Romania", "averages": [88.33, 75, 65.67]}
  ]
}
```

With no `country` parameter (`GET /api/indicators/MDG_0000000020/period-averages`) the answer
is 200 with the five default periods and `"series": []`.

### Status codes

| Request | Status | Body |
|---|---|---|
| `/api/indicators/NOPE/period-averages?country=ROU` | **404** | `{"detail":"unknown indicator 'NOPE'"}` |
| `...MDG_0000000020/period-averages?country=ROU&first_year=2010&last_year=2009` | **422** | `{"detail":"first_year 2010 is after last_year 2009"}` |
| `...MDG_0000000020/period-averages?country=C00&…&country=C20` (21 countries) | **422** | `{"detail":"at most 20 countries, got 21"}` |
| `...MDG_0000000020/period-averages?country=ROU&period_years=0` | **422** | FastAPI validation (`Query(ge=1)`): `{"detail":[{"type":"greater_than_equal","loc":["query","period_years"],"msg":"Input should be greater than or equal to 1",...}]}` |
| `...MDG_0000000020/period-averages?first_year=abc` | **422** | FastAPI validation: `{"detail":[{"type":"int_parsing","loc":["query","first_year"],...}]}` |
| `/api/docs` | 200 | Swagger UI |
| `/api/openapi.json` | 200 | OpenAPI 3.1 schema |
| `/docs`, `/redoc` | 404 | moved to `/api/docs`; ReDoc turned off |
| `/period-averages`, `/` | 200 | HTML pages (not in the schema) |

The 404 and the first two 422 answers come from the service's domain errors
(`UnknownIndicatorError`, `InvalidQueryError`), which the REST controller maps to HTTP status
codes. The last two 422 answers are rejected by FastAPI before the service is called.

## Requests made by the page (developer tools view)

Recorded with headless Chrome while opening `/period-averages` and changing the filters (the
same list that the Network tab of the developer tools shows):

| Step | Method | Request | Type | Status |
|---|---|---|---|---|
| open the page | GET | `/period-averages` | document | 200 |
| | GET | `/static/js/period-averages-page.js` | script | 200 |
| | GET | `https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js` | script | 200 |
| | GET | `/static/js/period-averages-model.js`, `api-client.js`, `period-averages-view.js` | script | 200 |
| | GET | `/api/indicators` and `/api/regions` (in parallel, `Promise.all`) | fetch | 200 |
| | GET | `/api/countries?region=Europe+%26+Central+Asia` | fetch | 200 |
| | GET | `/api/indicators/MDG_0000000020/period-averages?first_year=2000&last_year=2023&period_years=5&country=ROU&country=MDA&country=UKR&country=POL&country=FRA` | fetch | 200 |
| period length → 10 years | GET | `...period-averages?first_year=2000&last_year=2023&period_years=10&country=ROU&country=MDA&country=UKR&country=POL&country=FRA` | fetch | 200 |
| tick Bulgaria | GET | `...period_years=10&country=ROU&country=MDA&country=UKR&country=POL&country=FRA&country=BGR` | fetch | 200 |
| indicator → treatment success | GET | `/api/indicators/SH.TBS.CURE.ZS/period-averages?...&country=BGR` | fetch | 200 |

After the first load, only `fetch` requests for JSON appear. The document is never requested
again.

## Screenshots (taken by the assistant)

The page on first load: TB incidence, Europe & Central Asia, 5-year periods, Romania, Moldova,
Ukraine, Poland and France.

![Averages per period, defaults](img/lab4_period_averages_default.png)

After choosing 10-year periods and ticking Bulgaria. The lines already on the chart keep their
colors.

![Averages per period after changing filters](img/lab4_period_averages_changed.png)

Tuberculosis treatment success rate: missing periods are "—" in the table and gaps in the lines.

![Missing values](img/lab4_period_averages_missing_values.png)

The server-side page with the shared navigation bar:

![Observations page with navigation](img/lab4_observations_with_nav.png)

The API documentation at `/api/docs`:

![API docs](img/lab4_api_docs.png)

## How it is built

| Layer | File | Contents |
|---|---|---|
| REST API | `app/controllers/api/reference_data_api.py` | `/api/regions`, `/api/countries`, `/api/indicators` |
| | `app/controllers/api/period_average_api.py` | `/api/indicators/{code}/period-averages`, domain errors → 404/422 |
| | `app/controllers/api/schemas.py` | DTOs with `from_domain()` / `from_option()`; `Decimal` → JSON number |
| Page shell | `app/controllers/period_average_page_controller.py` | `/period-averages` (`include_in_schema=False`), no service, no database |
| | `app/templates/period_averages.html`, `app/templates/base.html` | empty controls, Chart.js from the CDN; shared layout and navigation |
| Client | `app/static/js/api-client.js` | the only `fetch()`, one function per endpoint, `ApiError` |
| | `app/static/js/period-averages-model.js` | defaults, `ColorSlots`, at most 8 countries, `toTable()`, `toChart()` |
| | `app/static/js/period-averages-view.js` | drop-downs, table, Chart.js chart; `textContent` only |
| | `app/static/js/period-averages-page.js` | page controller, `AbortController` |
| Service | `app/services/period_average_service.py` | `PeriodAverageService`, periods, rounding, `UnknownIndicatorError`, `InvalidQueryError` |
| | `app/services/observation_service.py` | `list_countries(region)`, `list_indicators()`, `list_regions()` for the API |
| Data access | `app/repositories/period_average_repository.py` | averages computed in PostgreSQL (period start expression in a subquery, then `GROUP BY`) |
| Shared types | `app/domain.py` | `IndicatorInfo`, `PeriodAverageQuery`, `PeriodAverage` |
| Wiring | `app/dependencies.py`, `app/main.py` | `get_period_average_service()`; routers, `/static`, `/api/openapi.json`, `/api/docs` |

Differences from the course reference: the defaults are TB incidence (`MDG_0000000020`) for
Romania, Moldova, Ukraine, Poland and France instead of life expectancy, because this project is
about tuberculosis. The pages keep the project's own orange and gray style instead of Pico CSS,
so there is no separate dark-mode palette for the chart. `Sex` stays in `app/domain.py` as in
lab 3, and the repository compares `Observation.sex` with `Sex.BTSX.value`.

## Tests

`python -m pytest`: **115 passed**, 0 skipped (2026-12-16).

| File | Layer | How |
|---|---|---|
| `tests/test_period_average_service.py` | service | fake repository in memory: periods, validation, half-up rounding, series |
| `tests/test_period_average_repository.py` | data access | real PostgreSQL in a temporary `test_<random>` schema, rolled back after each test |
| `tests/test_period_average_api.py` | REST controller | `TestClient` with a fake service: JSON shape, numbers not strings, parameters, 404/422; full-stack tests on PostgreSQL |
| `tests/test_reference_data_api.py` | REST controller | fake `ObservationService`; `/api/docs` and the OpenAPI paths; full-stack tests on PostgreSQL |
| `tests/test_period_average_page_controller.py` | page shell | the HTML, the navigation and the four scripts are served without a database; only `api-client.js` calls `fetch` |
| `tests/test_architecture.py` | all | the dependency rule now also covers `app/controllers/api/` and the layers of the browser code |

The database tests use `TEST_DATABASE_URL`, or `DATABASE_URL` from `.env` or the default in
`app/database.py`. If PostgreSQL is not reachable they are skipped. The JavaScript is checked by
hand in the browser.

## Known issues

- Two region names from the World Bank data end with a space (`"Latin America & Caribbean "`,
  `"Sub-Saharan Africa "`). The API returns them as stored. Fixing this belongs in the lab 2 ETL
  (`transform_worldbank.py`), followed by a re-import.
- The lab 3 Observations page still shows the raw sex codes (`MLE`, `FML`, `BTSX`) in its Sex
  drop-down.
- The browser asks for `/favicon.ico`, which answers 404. This does no harm.
