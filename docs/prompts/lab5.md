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
- Prompt: "This is Lab 5. Please begin the work." Sent together with the lab PDF (20 pages).
- Result: the assistant read the PDF and, as Task 5.1 asks, proposed the plan of two analyses before
  writing any code: a per-country OLS trend of TB incidence (2000–2023, and again up to 2019), and a
  classification of whether TB incidence fell by at least 30% between 2000–2004 and 2015–2019, from
  start-period indicators, with a baseline, KNN and SVM, hold-out and leave-one-out. The plan is
  in `docs/lab5_results.md` (Task 5.1).
- Your changes: _to be filled in by Vlad after review._

## Prompt 2 – Lab 5: approval of the plan

- Tool and model: Grok Bot (model: not disclosed)
- Date: 2026-12-16
- Prompt: "Yes, please proceed with this plan."
- Result: the assistant implemented the approved plan without changing the analyses, on the
  branch `lab5` (created from `origin/main` at `335cc4c`), in these commits:
  - `1589dec` Lab 5: Task 5.1 plan of the trend and classification analyses (docs):
    `docs/lab5_results.md` (plan) and this file.
  - `4b44258` Lab 5: TB incidence trend per country with OLS slope and 95% CI (backend):
    `app/errors.py`, domain types in `app/domain.py`, `app/repositories/analysis_repository.py`
    (`yearly_values()`), `app/services/analysis_service.py` (`trends()`), scipy and statsmodels in
    `requirements.txt`; tests `tests/test_analysis_service.py`, `tests/test_analysis_repository.py`.
  - `f3d74c3` Lab 5: REST endpoint for the TB incidence trends with a Plotly figure (backend):
    `app/controllers/api/analysis_api.py`, `errors.py`, `figures.py`, the DTOs in `schemas.py`, the
    wiring in `app/dependencies.py` and `app/main.py`, plotly; test `tests/test_analysis_api.py`.
  - `41858d5` Lab 5: Analysis page with the trend form, table, figure and explanations (frontend):
    `app/controllers/analysis_page_controller.py`, `app/templates/analysis.html`, the nav link in
    `base.html`, `analysis-page.js`, `analysis-model.js`, `analysis-view.js`, `fetchTrends()` in
    `api-client.js`; test `tests/test_analysis_page_controller.py`.
  - `97d8c20` Lab 5: classification algorithms with parameter descriptions and confusion-matrix
    metrics (backend): `app/ml/algorithms.py`, `app/ml/metrics.py`, scikit-learn; tests
    `tests/test_ml_algorithms.py`, `tests/test_ml_metrics.py`.
  - `ab5056c` Lab 5: dataset without leakage and hold-out / leave-one-out evaluation for the 30% TB
    fall (backend): `app/services/classification_service.py`, `country_means()` in the repository,
    the request/result types; tests `tests/synthetic_countries.py`,
    `tests/test_classification_service.py`.
  - `ad5e6e0` Lab 5: REST endpoints for the algorithms and the classification evaluations
    (backend): `app/controllers/api/ml_api.py` and its DTOs; test `tests/test_ml_api.py`.
  - `71ea7f7` Lab 5: Classification page with inputs from the parameter descriptions, result and
    run comparison (frontend): `classification_page_controller.py`, `classification.html`,
    `classification-page.js`, `classification-model.js`, `classification-view.js`; test
    `tests/test_classification_page_controller.py`.
  - `5a5f835` Lab 5: architecture test covers the machine learning layer and the new pages.
  - `dedf754` Lab 5: Task 5.2-5.5 results, screenshots and interpretation (docs).
  - The commit that adds this list and the Lab 5 section of `README.md`.

  The assistant ran the app on the real database, made the screenshots and wrote the
  interpretations. Two changes it made to its own code after checking the running page: the axis
  title no longer repeats the unit already in the indicator name, and a constant series (Nigeria,
  Bangladesh) gets slope 0 and p = 1 instead of NaN. Both fixes went into the backend commits above.
- Your changes: _to be filled in by Vlad after review (what was corrected, rejected or rewritten,
  and why; "none" if the code was kept as generated)._

## Prompt 3 – Lab 5: publish the work and revise the prompt wording

- Tool and model: Grok Bot (model: not disclosed)
- Date: 2026-12-16
- Prompt: "Please publish Lab 5 on the main branch, and rewrite the documented prompts in a more professional style. The current wording is too informal for the submission."
- Result: the branch `lab5` was rebased onto `origin/main` (`d0c7621`), keeping the two earlier edits to `docs/prompts/lab4.md`. The prompt lines in `docs/prompts/lab4.md` and `docs/prompts/lab5.md` were rewritten in professional English, without changing what was asked. The commit hashes listed above were updated to the rebased commits. This documentation change is committed separately.
- Your changes: _to be filled in by Vlad after review._
