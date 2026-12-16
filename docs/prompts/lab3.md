# Lab 3 – AI Prompts Used

## Architecture & structure

**Prompt:**  
"Create a layered architecture for a FastAPI + SQLAlchemy app that shows TB observations. Layers: domain, repositories, services, controllers, templates, dependencies. Controllers must not import SQLAlchemy. Services must not import FastAPI."

## Domain model

**Prompt:**  
"Define frozen dataclasses for ObservationCriteria and ObservationListItem. Include optional filters: country_iso3, indicator_code, region, year_from, year_to, sex. Sex should be an Enum with MLE, FML, BTSX."

## Repository

**Prompt:**  
"Write an ObservationRepository that takes a Session and implements find(), count(), list_countries(), list_indicators(), list_regions(). Use SQLAlchemy select and joins. No business logic."

## Service

**Prompt:**  
"Write an ObservationService that receives the repository and implements get_page() with pagination and get_filter_options(). No SQL, no HTTP."

## Controller & template

**Prompt:**  
"Create a FastAPI router that uses dependency injection for the service. Convert query parameters into ObservationCriteria and render observations.html with Jinja2. Include a region and sex dropdown."

## Tests

**Prompt:**  
"Write a test that parses all Python files in app/ and verifies that no layer imports from a higher layer (dependency rule)."

## Layer tests and documentation (completion)

**Prompt:**
- Write tests for each layer of the existing app (domain, repository, service, controller), based on the real modules, not invented ones.
- Controller tests should use FastAPI `TestClient` with dependency overrides / fakes so they do not need a live Postgres.
- Repository tests should also avoid a live Postgres where possible (in-memory SQLite).

**Prompt:**
- Extend `tests/test_architecture.py` so it enforces the dependency rule by parsing imports with `ast`: domain imports nothing from other app layers; the repository must not import controllers or the service; the service must not import controllers or FastAPI; controllers must not import the repository or SQLAlchemy directly.
- Adapt the checks to the real package layout (`app/domain.py`, `app/repositories/`, `app/services/`, `app/controllers/`, `app/dependencies.py`).

**Prompt:**
- Document the region filter from Task 3.2 from the real files and functions: domain/filter object, repository query join on `country.region`, service, controller query parameter, and template dropdown.
- Update `docs/lab3_results.md` with the Task 3.1 architecture explanation and the Task 3.2 explanation, keeping the existing screenshots.
- Add the prompts used for the tests and documentation to `docs/prompts/lab3.md`.

**Prompt:**
- Make separate, clean commits with messages prefixed `Lab 3:`.
- Do not commit `.env`, `data/raw/`, `.venv`, `__pycache__` or `.pytest_cache`.
