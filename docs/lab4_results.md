# Lab 4 – Client-side rendering and REST API: results

Project: Global Health – Tuberculosis Burden (FastAPI + SQLAlchemy + PostgreSQL).
Branch with the work: `lab4`. Every request and answer below was captured on 2026-12-16 from the
running application (`uvicorn app.main:app --reload`) on a local PostgreSQL 17 database loaded
with the repository's ETL scripts (`etl.import_worldbank`, `etl.import_who`): 217 countries,
5 indicators, 22,747 observations (all `BTSX`, both sexes).

> **Note.** The statements of Task 4.1, Task 4.2 and Task 4.4 are not in the lab PDF; only the
> deliverables list mentions them ("the requests, answers and explanations from Task 4.1, the
> screenshots and the comparison from Task 4.2 … and the explanation from Task 4.4"). The three
> sections below follow that description and the lab objectives in section 4.1 of the PDF. If the
> real statements turn out to ask for something else, these sections have to be adjusted.

---

## Task 4.1 – Requests, answers and explanations

The requests below were sent again with `curl` on 2026-12-16 to the application running with
`uvicorn` on the local PostgreSQL database (217 countries, 5 indicators, 22,747 observations).
The status codes and JSON bodies are the real answers. More examples are in
[REST API: real requests and answers](#rest-api-real-requests-and-answers).

### Resources and URIs

The API exposes four resources. The lookup lists are collections; the averages are a
sub-resource of one indicator, identified by its code in the path:

| URI | Resource |
|---|---|
| `/api/regions` | the list of World Bank regions |
| `/api/countries` | the list of countries, optionally restricted to one region |
| `/api/indicators` | the list of indicators |
| `/api/indicators/{indicator_code}/period-averages` | the averages per period of one indicator |

All four are read with `GET`; the API does not change any data. The indicator is part of the
path because it identifies *what* is asked for. The countries, the years and the period length
only narrow the answer, so they are query parameters. The description of the API (OpenAPI 3.1)
is at `/api/openapi.json`, and `/api/docs` shows it as Swagger UI.

### GET /api/regions → 200

```text
curl -s "http://127.0.0.1:8000/api/regions"
```

```json
["East Asia & Pacific","Europe & Central Asia","Latin America & Caribbean ","Middle East, North Africa, Afghanistan & Pakistan","North America","South Asia","Sub-Saharan Africa "]
```

The answer is a plain JSON array of strings, because the page only needs the region names for
its drop-down. Two names end with a space, which comes from the World Bank data (see
[Known issues](#known-issues)).

### GET /api/countries and GET /api/countries?region=… → 200

```text
curl -s "http://127.0.0.1:8000/api/countries"
curl -s "http://127.0.0.1:8000/api/countries?region=Europe%20%26%20Central%20Asia"
```

Without `region` the answer has all 217 countries; with `region=Europe & Central Asia` it has
58. Both are sorted by name. Shortened:

```json
[{"iso3":"ALB","name":"Albania"},{"iso3":"AND","name":"Andorra"},{"iso3":"ARM","name":"Armenia"},
 {"iso3":"AUT","name":"Austria"}, ...
 {"iso3":"GBR","name":"United Kingdom"},{"iso3":"UZB","name":"Uzbekistan"}]
```

`region` is an optional query parameter. Its value contains spaces and `&`, so it has to be
percent-encoded (`%20`, `%26`); `api-client.js` builds it with `URLSearchParams`. A region that
does not exist (`?region=Atlantis`) is not an error: the answer is 200 with an empty list `[]`,
because the list of countries of that region is simply empty.

### GET /api/indicators → 200

```json
[{"code":"SH.XPD.CHEX.GD.ZS","name":"Current health expenditure (% of GDP)"},{"code":"NY.GDP.PCAP.CD","name":"GDP per capita (current US$)"},{"code":"SH.DYN.AIDS.ZS","name":"Prevalence of HIV (% of population ages 15-49)"},{"code":"MDG_0000000020","name":"TB incidence (per 100 000 population)"},{"code":"SH.TBS.CURE.ZS","name":"Tuberculosis treatment success rate"}]
```

Each country or indicator is an object with its identifier (`iso3` or `code`) and its display
name. The identifier is what the page sends back to the API; the name is what the user sees.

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

- **Path parameter.** `MDG_0000000020` (TB incidence) is the `{indicator_code}` in the path.
- **Repeated query parameter.** `country` is given once per country. This is how a list is sent
  in a query string; FastAPI collects the values into a list. The page does the same with
  `params.append("country", iso3)`.
- **Defaults.** `first_year`, `last_year` and `period_years` were left out, so the defaults
  `2000`, `2023` and `5` are used: five periods, the last one shorter (2020–2023).
- **Shape.** `periods` is listed once, and each series has one value per period in the same
  order, so the page can use the labels as table columns and as the x axis of the chart. The
  series are sorted by country name (France before Romania), not in the order of the request.
- **Numbers.** The averages are JSON numbers (`11.4`), not strings.

### Repeated country, no country, unknown country

```text
curl -s "http://127.0.0.1:8000/api/indicators/MDG_0000000020/period-averages?country=ROU&country=ROU&country=FRA"
curl -s "http://127.0.0.1:8000/api/indicators/MDG_0000000020/period-averages"
curl -s "http://127.0.0.1:8000/api/indicators/MDG_0000000020/period-averages?country=ZZZ"
```

All three answer 200. `country=ROU` given twice gives exactly the same body as the request
above: a repeated country is kept once. With no `country` at all, or with a country code that
does not exist (`ZZZ`), the answer has the indicator and the five default periods, but
`"series": []`.

### Other parameters: period length and years → 200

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
    {"country_iso3": "ROU", "country_name": "Romania", "averages": [88.33, 75.0, 65.67]}
  ]
}
```

### Missing data → null

For the tuberculosis treatment success rate some countries have no value in some periods:

```text
curl -s "http://127.0.0.1:8000/api/indicators/SH.TBS.CURE.ZS/period-averages?country=FRA&country=POL&country=UKR&first_year=2000&last_year=2023&period_years=5"
```

```json
"series": [
  {"country_iso3": "FRA", "country_name": "France",  "averages": [null, null, null, 25.25, 32.75]},
  {"country_iso3": "POL", "country_name": "Poland",  "averages": [71.6, 75.2, 61.2, 53.5, null]},
  {"country_iso3": "UKR", "country_name": "Ukraine", "averages": [null, 68, 70, 76.6, 76.5]}
]
```

A missing average is `null`, not `0`, so the client can tell "no data" from a real zero. The
table shows "—" and the chart leaves a gap.

### Status codes

| Request | Status | Body |
|---|---|---|
| `/api/indicators/NOPE/period-averages?country=ROU` | **404** Not Found | `{"detail":"unknown indicator 'NOPE'"}` |
| `...MDG_0000000020/period-averages?country=ROU&first_year=2010&last_year=2009` | **422** Unprocessable Content | `{"detail":"first_year 2010 is after last_year 2009"}` |
| `...MDG_0000000020/period-averages?country=C00&…&country=C20` (21 countries) | **422** | `{"detail":"at most 20 countries, got 21"}` |
| `...MDG_0000000020/period-averages?country=ROU&period_years=0` | **422** | `{"detail":[{"type":"greater_than_equal","loc":["query","period_years"],"msg":"Input should be greater than or equal to 1","input":"0","ctx":{"ge":1}}]}` |
| `...MDG_0000000020/period-averages?first_year=abc` | **422** | `{"detail":[{"type":"int_parsing","loc":["query","first_year"],"msg":"Input should be a valid integer, unable to parse string as an integer","input":"abc"}]}` |

- **200 OK**: the request was understood and answered.
- **404 Not Found**: the URI names an indicator that does not exist. The service raises
  `UnknownIndicatorError`, and the REST controller turns it into 404.
- **422 Unprocessable Content**: the request is well formed but cannot be processed. There are
  two kinds. The rules of the service (`first_year` after `last_year`, more than 20 countries)
  raise `InvalidQueryError`, which the controller turns into 422 with `detail` as a string. The
  type and range checks of FastAPI (`period_years` at least 1, integers) reject the request
  before the service is called, and their `detail` is a list of error objects.

### Data transfer objects (DTOs)

The JSON answers are defined by Pydantic models in `app/controllers/api/schemas.py`:
`CountryResponse`, `IndicatorResponse`, `IndicatorDetailResponse`, `PeriodResponse`,
`CountrySeriesResponse` and `PeriodAveragesResponse`. Each one is built from the domain or
service type with `from_domain()` or `from_option()`. They are separate from the domain types
(`IndicatorInfo`, `PeriodAverage`, `PeriodAverageReport`) and from the SQLAlchemy models for
three reasons:

1. **Contract.** The JSON is what other programs rely on. If a domain field or a database
   column is renamed, the DTO keeps the old JSON name, and only `from_domain()` changes.
2. **Numbers.** The service computes the averages as `Decimal`. Pydantic would serialize a
   `Decimal` as a string (`"11.4"`), but the chart needs numbers, so the DTO converts them to
   `float` (`_to_number()`), and `null` stays `null`.
3. **Only the needed fields.** The DTOs expose only what a client needs, for example `iso3`
   and `name` for a country, not the region, the database id or the observations. The database
   models never leave the repository layer.

## Task 4.2 – Screenshots and comparison

Section 4.9 of the PDF says that the JavaScript is checked by hand in the browser (Task 4.2).
The screenshots below were taken on 2026-12-16 with Google Chrome 157 and its real DevTools,
opened in a separate window, while `/period-averages` was loaded from the local application.

### The Network tab while the page loads and after changing a filter

![DevTools Network tab after loading /period-averages and after changing a filter](img/lab4_task42_network.png)

- **(a) After loading `/period-averages`.** The first request is the document
  `period-averages` (type `document`). Then come the scripts: `chart.umd.min.js` from the CDN
  and the four modules `period-averages-page.js`, `api-client.js`, `period-averages-model.js`
  and `period-averages-view.js` (type `script`). The initiator column shows that the page loads
  `period-averages-page.js`, which imports the other modules. After that the page makes four
  requests of type `fetch`, all started by `api-client.js`: `/api/indicators`, `/api/regions`,
  `/api/countries?region=Europe+%26+Central+Asia` and the averages
  `/api/indicators/MDG_0000000020/period-averages?first_year=2000&last_year=2023&period_years=5&country=ROU&country=MDA&country=UKR&country=POL&country=FRA`.
  All 10 requests answer 200. The scripts show "(memory cache)" in the Size column because the
  page had been opened once before in the same browser.
- **(b) After changing Period length to 10 years and ticking Bulgaria.** Two new requests
  appear at the end, both `fetch` from `api-client.js`:
  `...period-averages?first_year=2000&last_year=2023&period_years=10&country=ROU&country=MDA&country=UKR&country=POL&country=FRA`
  and the same with `&country=BGR` added. The log now has 12 requests. The document and the
  scripts are not requested again.

The names in the list are shortened by DevTools; the full URLs are in the table
[Requests made by the page](#requests-made-by-the-page-developer-tools-view).

### One JSON response in DevTools

![DevTools Response tab of the last period-averages request](img/lab4_task42_response.png)

The Response tab of the last request (10-year periods, six countries). It shows the JSON that
the API returned: the indicator `MDG_0000000020` "TB incidence (per 100 000 population)", the
three periods `2000–2009`, `2010–2019` and `2020–2023`, and the series of Bulgaria, France,
Moldova and Poland (Romania and Ukraine follow below). The averages are numbers, as explained
in Task 4.1.

### Comparison: client-side rendering and server-side rendering

The full comparison is in the table
[Client-side rendering compared with the server-side rendering of lab 3](#client-side-rendering-compared-with-the-server-side-rendering-of-lab-3).
In short:

- On the **Observations** page (lab 3, server-side rendering) every change of a filter is a new
  request, and the server answers with a complete HTML page built by Jinja2. The Network tab
  would show a new `document` request for every change.
- On the **Averages per period** page (lab 4, client-side rendering) the server sends the HTML
  shell and the scripts only once. The Network tab confirms this: after the first load, the only
  new requests are `fetch` requests for JSON, and the page updates the table and the chart
  without reloading. The answers are much smaller (under 1 KB of JSON instead of about 30 KB of
  HTML), and the same API can be used by other clients, such as `curl` or a notebook.
- The price is that the page needs JavaScript (without it, only the empty shell is shown), and
  that the code is written in two languages with the API as the contract between them.

## Task 4.4 – Explanation

> **Interpretation.** The statement of Task 4.4 is not in the lab PDF. This section explains the
> client-side architecture in layers and how a filter change flows through them, which matches
> objective 5 of the lab ("Organize the browser code in layers too"). If Task 4.4 asks for
> something else, this section has to be replaced.

### The layers in the browser

Like the server, the browser code is split into layers, each in its own module:

| Layer | Module | Responsibility | Does not know |
|---|---|---|---|
| Data access | `api-client.js` | one function per endpoint (`fetchRegions`, `fetchCountries`, `fetchIndicators`, `fetchPeriodAverages`); the only `fetch()` in the code; turns an error answer into `ApiError` with the status and `detail` | the page, the DOM |
| Model | `period-averages-model.js` | defaults (TB incidence, Europe & Central Asia, five countries, 2000–2023, 5-year periods), at most 8 countries, `ColorSlots`, `toTable()`, `toChart()`, `countriesWithoutData()` | `fetch`, the DOM |
| View | `period-averages-view.js` | draws the drop-downs, the country list, the table, the Chart.js chart and the status line; sets text with `textContent` only | `fetch`, the rules of the page |
| Page controller | `period-averages-page.js` | listens to the filters, keeps the current selection, calls the other three layers in order | the URLs of the API, the HTML details |

The dependencies go in one direction: the page controller uses the data access, the model and
the view; the other modules do not use the controller. `tests/test_architecture.py` and
`tests/test_period_average_page_controller.py` check that only `api-client.js` calls `fetch`.

Only `api-client.js` calls `fetch` so that the addresses and the JSON contract of the API are
in one place. If an endpoint changes, only this module changes. It also builds the query string
with `URLSearchParams` (so `&` and spaces are encoded) and handles errors in one way. The model
can be reasoned about without a browser, because it only transforms data, and the view only
draws what it is given.

### How a filter change flows through the layers

Example: the user changes **Period length** from 5 to 10 years.

1. The `change` event of the drop-down reaches the listener that the page controller set up in
   `listen()`.
2. The controller calls `refresh()`. It cancels the previous request if one is still running
   (`this.pendingRequest?.abort()`), reads the current values with `currentQuery()` (indicator,
   selected countries, 2000, 2023, period length) and shows "Loading…" through the view.
3. If no country is selected, no request is sent: the controller clears the results and the
   view shows "Choose at least one country."
4. Otherwise it creates a new `AbortController` and calls
   `fetchPeriodAverages(query, request.signal)` from `api-client.js`, which sends
   `GET /api/indicators/MDG_0000000020/period-averages?...&period_years=10&country=...`.
5. The answer comes back as parsed JSON. The controller updates `ColorSlots` with the selected
   countries, so countries that stay selected keep their color.
6. `renderReport()` asks the model to shape the JSON: `toTable(report)` gives the columns and
   rows, `toChart(report, colorSlots)` gives the labels, the lines and their colors.
7. The view draws them with `renderTable()` and `renderChart()`. The controller then asks
   `countriesWithoutData()` whether a selected country has no data and shows that in the status
   line.

Other filters follow the same path. Changing the indicator only calls `refresh()`. Ticking a
country updates `selectedIso3s` first. Changing the region first loads the countries of that
region (`fetchCountries`), keeps the ticked countries that belong to the new region, redraws
the country list and then calls `refresh()`. If the API answers with an error, `api-client.js`
throws `ApiError`, and the controller shows "Could not load the data: …" in the status line.

### AbortController

Requests are answered in the order the server finishes them, not necessarily in the order they
were sent. If the user ticks two countries quickly, the answer for one country could arrive
after the answer for two and overwrite it. Before sending a new request, `refresh()` therefore
aborts the previous one; `fetch` then rejects with an `AbortError`, which the controller
ignores. Only the answer to the latest filters is drawn.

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
