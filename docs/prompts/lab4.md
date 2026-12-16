# Lab 4 – AI prompts

This file lists every prompt sent to an AI assistant for Lab 4, in order, as the lab requires.

All Lab 4 code in this branch was produced by the assistant from two sources: the lab PDF
("Lab 4 – Global Health Data Platform: Client-side rendering and REST API") and the course
reference implementation (github.com/feliciacricri/global-health-app, Lab 4 state at commit
`57fddea`). The assistant adapted that code to this project's models, services, templates and
orange and gray style. No Lab 4 code was written by hand without the assistant.

## Prompt 1 – Lab 4: REST API, client-side page, tests and docs

- Tool and model: Grok Bot (model: not disclosed)
- Date: 2026-12-16
- Prompt: "asta este lab 4" ("this is lab 4"), sent together with the lab PDF
  `Lab 4 - CSP in Global Health.pdf` (15 pages).
- Result: the assistant read the PDF, compared it with `main` (Lab 3, `ac53b15`) and with the
  reference implementation, and made these commits on the branch `lab4`:
  - `46a6108` Lab 4: REST API for the lookup lists (backend). Adds
    `app/controllers/api/__init__.py`, `schemas.py` and `reference_data_api.py`,
    `list_countries(region)`, `list_indicators()` and `list_regions()` in `ObservationService`,
    the region filter in `ObservationRepository.list_countries`, and the OpenAPI move to
    `/api/openapi.json` and `/api/docs` in `app/main.py`. Tests: `tests/conftest.py` (temporary
    PostgreSQL schema) and `tests/test_reference_data_api.py`.
  - `8e68633` Lab 4: REST API for per-period indicator averages (backend). Adds the domain types
    in `app/domain.py`, `app/services/period_average_service.py`,
    `app/repositories/period_average_repository.py`,
    `app/controllers/api/period_average_api.py`, the DTOs in `schemas.py` and the wiring in
    `app/dependencies.py`. Tests: `tests/test_period_average_service.py`,
    `tests/test_period_average_repository.py`, `tests/test_period_average_api.py`.
  - `c62f382` Lab 4: client-side rendered filters (frontend). Adds
    `app/controllers/period_average_page_controller.py`, `app/controllers/templating.py`,
    `app/templates/period_averages.html`, the shared orange and gray `base.html` with
    navigation, `observations.html` now extending `base.html`, `app/static/js/*.js` (filters),
    and `/static` in `app/main.py`. Test: `tests/test_period_average_page_controller.py`.
  - `630eac8` Lab 4: client-side rendered table and chart (frontend). Adds the table, the
    Chart.js chart, `ColorSlots`, `toTable()`, `toChart()` and `AbortController`.
  - `6a63804` Lab 4: architecture test covers the REST API and the browser layers
    (`tests/test_architecture.py`).
  - The documentation commit that adds this file, `docs/lab4_results.md`, the screenshots in
    `docs/img/` and the Lab 4 section of `README.md`.
- Your changes: what the assistant changed compared with the reference implementation:
  - The defaults are TB incidence (`MDG_0000000020`) for Romania, Moldova, Ukraine, Poland and
    France instead of life expectancy, because the project is about tuberculosis.
  - `Sex` stays in `app/domain.py` (lab 3 layout); the repository compares with
    `Sex.BTSX.value`, because `Observation.sex` is a plain string column here.
  - `/api/regions` maps the lab 3 `Option` list to plain names.
  - The pages use the project's own orange and gray CSS instead of Pico CSS, so there is no
    separate dark-mode palette for the chart.
  - The y-axis title does not repeat the unit when the indicator name already contains it.
  - The test data uses this project's TB indicators.
  - Vlad's own review, corrections or rejections: TODO, fill in after reviewing the branch.
