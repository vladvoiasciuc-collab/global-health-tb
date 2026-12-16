# Lab 3 – Results

## Task 3.1 – Layered architecture

The web app is split into layers under `app/`. Each layer has a single job:

| Layer | Path | Responsibility |
|-------|------|----------------|
| Domain | `app/domain.py` | Filter and display types (`ObservationCriteria`, `ObservationListItem`, `FilterOptions`, `Option`, `Sex`). No I/O. |
| Repository | `app/repositories/observation_repository.py` | SQLAlchemy queries against `Observation`, `Country` and `Indicator`. |
| Service | `app/services/observation_service.py` | Pagination rules and filter-option assembly. No HTTP, no SQL. |
| Controller | `app/controllers/observation_controller.py`, `app/controllers/form_fields.py` | HTTP query parameters and the HTML page. |
| Composition root | `app/dependencies.py`, `app/main.py` | `get_observation_service` wires `ObservationRepository` into `ObservationService`; `create_app` mounts the router. |

The template `app/templates/observations.html` keeps the orange + gray table UI. Pages are served at `/`.

Dependency rule (enforced by `tests/test_architecture.py`):

- Domain imports nothing from other `app` layers, FastAPI or SQLAlchemy.
- The repository must not import controllers or the service.
- The service must not import controllers or FastAPI (and does not import SQLAlchemy).
- Controllers must not import the repository, the models, the database module or SQLAlchemy; they reach data only through `ObservationService`, injected via `get_observation_service`.

### Tests

All tests run with `pytest` from the repository root and do not need a live PostgreSQL database.

| File | What it covers |
|------|----------------|
| `tests/test_architecture.py` | Dependency rule between layers (imports parsed with `ast`), the expected import layout, and the presence of the layered modules. |
| `tests/test_domain.py` | `Sex` codes, default and frozen `ObservationCriteria`, region and sex on the criteria, `ObservationListItem` and `FilterOptions`. |
| `tests/test_repository.py` | `find`/`count` on an in-memory SQLite database: stable order, region filter through the country join, country/indicator/year/sex filters, limit/offset, sorted dropdown options that skip null regions. |
| `tests/test_service.py` | Page size and page number validation, offset and pagination flags, empty results, total pages never zero, sex labels in the filter options. |
| `tests/test_observation_service.py` | `get_page` returns an `ObservationPage` and calls the repository; a non-positive page size is rejected. |
| `tests/test_controller.py` | Page rendering with FastAPI `TestClient` and a fake service: query parameters parsed into criteria (including region), blank/invalid filters become `None`, pagination links keep the filters, `page` below 1 is rejected. |
| `tests/test_form_fields.py` | `blank_to_none`, `to_int_or_none` and `to_sex_or_none`. |

### Application screenshots

#### Observations page (default view)

22,747 rows, page 1 of 1138, no filter applied.

![Main page](../screenshots/lab3_main.png)

#### Filters applied (Romania, Europe & Central Asia, 2000–2010)

![Filters applied](../screenshots/lab3_filter.png)

### Screenshot placeholders (Task 3.1)

#### Screenshot – package structure

> **Placeholder (Task 3.1):** screenshot of the `app/` tree showing `domain.py`, `repositories/`, `services/`, `controllers/`, `dependencies.py` and `main.py`.
>
> Save as `screenshots/lab3_package_structure.png` and replace this note with:
>
> `![Package structure](../screenshots/lab3_package_structure.png)`

#### Screenshot – tests passing

> **Placeholder (Task 3.1):** screenshot of `pytest` output with all tests passing.
>
> Save as `screenshots/lab3_pytest.png` and replace this note with:
>
> `![pytest results](../screenshots/lab3_pytest.png)`

## Task 3.2 – Region filter through every layer

The region filter is a first-class field and is applied in every layer, the same way as country, indicator, sex and year. Nothing in the controller talks to SQLAlchemy, and nothing in the repository talks to HTTP. The second screenshot above shows the filter applied with region "Europe & Central Asia".

### 1. Domain – filter object

`ObservationCriteria` in `app/domain.py` has an optional `region` field. `None` means "do not filter on this".

The same module also carries region on the display row (`ObservationListItem.region`) and on the dropdown data (`FilterOptions.regions`, a list of `Option`).

### 2. Repository – join on `country.region`

`ObservationRepository` never filters through a denormalized column on `observation`. `_matching_observations()` already joins `Country` on `Observation.country_iso3 == Country.iso3`. `_conditions()` then adds:

```python
if criteria.region is not None:
    conditions.append(Country.region == criteria.region)
```

`list_regions()` fills the dropdown: distinct non-null `Country.region` values, ordered by name, returned as `Option(value=region, label=region)`.

### 3. Service – pass-through and dropdown wiring

`ObservationService.get_page()` forwards the `ObservationCriteria` (including `region`) to `repository.find()` and `repository.count()`. It does not interpret the region itself.

`get_filter_options()` sets `regions=self._repository.list_regions()`.

### 4. Controller – query parameter

`observation_criteria()` in `app/controllers/observation_controller.py` reads the `region` query string, normalises empty values with `blank_to_none()`, and puts the result on `ObservationCriteria.region`.

`show_observations()` then:

- calls `service.get_page(criteria, page)` and `service.get_filter_options()`
- puts the current value in the template context as `filters["region"]`
- puts the dropdown choices in `regions`

The user never hits the repository from this layer. The service is injected by FastAPI through `get_observation_service` in `app/dependencies.py`.

### 5. Template – dropdown

`app/templates/observations.html` renders a "Region" `<select name="region">` next to Country, Indicator and Sex. Options come from `regions`. The current filter is marked `selected` when `filters.region == o.value`. Submitting the GET form keeps the choice on the query string, including when the pagination links are built with `request.url.include_query_params(page=...)`.

### How a request travels

`GET /?country=ROU&region=Europe+%26+Central+Asia&year_from=2000&year_to=2010` (the URL in the second screenshot)

1. Controller builds `ObservationCriteria(country_iso3="ROU", region="Europe & Central Asia", year_from=2000, year_to=2010)`.
2. Service asks the repository for page 1 of that criteria and for filter options.
3. Repository joins `observation` to `country` and keeps rows where `country.region = 'Europe & Central Asia'` (together with the country and year conditions).
4. Template shows only those rows and keeps "Europe & Central Asia" selected in the dropdown.

## Notes

- The application correctly displays TB observations with filtering and pagination.
- Screenshots confirm the UI works as expected after applying filters.
