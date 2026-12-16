# Lab 5 – AI prompts

This file lists every prompt sent to an AI assistant for Lab 5, in order, as the lab requires.

All Lab 5 code in this branch was produced by the assistant from two sources: the lab PDF
("Lab 5 – Global Health Data Platform: Data analysis, statistical visualization and
classification") and the course reference implementation (github.com/feliciacricri/global-health-app,
Lab 5 commits `3d455fb`, `36cfd02`, `4a4aa81`, `f73c3bc`). The assistant adapted the pattern to this
project's TB indicators and its orange and gray pages. No Lab 5 code was written by hand without
the assistant.

## Prompt 1 – Lab 5: read the lab and propose the plan

- Tool and model: Grok Bot (model: not disclosed)
- Date: 2026-12-16
- Prompt: "ok asta e lab 5, poti sa incepi" ("ok this is lab 5, you can start"), sent together with
  the lab PDF (20 pages).
- Result: the assistant read the PDF and, as Task 5.1 asks, proposed the plan of two analyses before
  writing any code: a per-country OLS trend of TB incidence (2000–2023, and again up to 2019), and a
  classification of whether TB incidence fell by at least 30% between 2000–2004 and 2015–2019, from
  start-period indicators, with a baseline, KNN and SVM, hold-out and leave-one-out. The plan is
  in `docs/lab5_results.md` (Task 5.1).
- Your changes: _to be filled in by Vlad after review._

## Prompt 2 – Lab 5: approval of the plan

- Tool and model: Grok Bot (model: not disclosed)
- Date: 2026-12-16
- Prompt: "Da, începe cu planul ăsta" ("Yes, start with this plan").
- Result: the assistant implemented the approved plan without changing the analyses, on the
  branch `lab5` (created from `origin/main` at `335cc4c`), in these commits:
  - `c426d42` Lab 5: Task 5.1 plan of the trend and classification analyses (docs):
    `docs/lab5_results.md` (plan) and this file.
  - `2db886f` Lab 5: TB incidence trend per country with OLS slope and 95% CI (backend):
    `app/errors.py`, domain types in `app/domain.py`, `app/repositories/analysis_repository.py`
    (`yearly_values()`), `app/services/analysis_service.py` (`trends()`), scipy and statsmodels in
    `requirements.txt`; tests `tests/test_analysis_service.py`, `tests/test_analysis_repository.py`.
  - `2b0783e` Lab 5: REST endpoint for the TB incidence trends with a Plotly figure (backend):
    `app/controllers/api/analysis_api.py`, `errors.py`, `figures.py`, the DTOs in `schemas.py`, the
    wiring in `app/dependencies.py` and `app/main.py`, plotly; test `tests/test_analysis_api.py`.
  - `17f94c6` Lab 5: Analysis page with the trend form, table, figure and explanations (frontend):
    `app/controllers/analysis_page_controller.py`, `app/templates/analysis.html`, the nav link in
    `base.html`, `analysis-page.js`, `analysis-model.js`, `analysis-view.js`, `fetchTrends()` in
    `api-client.js`; test `tests/test_analysis_page_controller.py`.
  - `17256ab` Lab 5: classification algorithms with parameter descriptions and confusion-matrix
    metrics (backend): `app/ml/algorithms.py`, `app/ml/metrics.py`, scikit-learn; tests
    `tests/test_ml_algorithms.py`, `tests/test_ml_metrics.py`.
  - `7d93510` Lab 5: dataset without leakage and hold-out / leave-one-out evaluation for the 30% TB
    fall (backend): `app/services/classification_service.py`, `country_means()` in the repository,
    the request/result types; tests `tests/synthetic_countries.py`,
    `tests/test_classification_service.py`.
  - `99c9ee2` Lab 5: REST endpoints for the algorithms and the classification evaluations
    (backend): `app/controllers/api/ml_api.py` and its DTOs; test `tests/test_ml_api.py`.
  - `e15b6c0` Lab 5: Classification page with inputs from the parameter descriptions, result and
    run comparison (frontend): `classification_page_controller.py`, `classification.html`,
    `classification-page.js`, `classification-model.js`, `classification-view.js`; test
    `tests/test_classification_page_controller.py`.
  - `42285a2` Lab 5: architecture test covers the machine learning layer and the new pages.
  - `6384e8c` Lab 5: Task 5.2-5.5 results, screenshots and interpretation (docs).
  - The commit that adds this list and the Lab 5 section of `README.md`.

  The assistant ran the app on the real database, made the screenshots and wrote the
  interpretations. Two changes it made to its own code after checking the running page: the axis
  title no longer repeats the unit already in the indicator name, and a constant series (Nigeria,
  Bangladesh) gets slope 0 and p = 1 instead of NaN. Both fixes went into the backend commits above.
- Your changes: _to be filled in by Vlad after review (what was corrected, rejected or rewritten,
  and why; "none" if the code was kept as generated)._
