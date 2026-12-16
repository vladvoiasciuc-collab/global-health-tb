// Page controller (client) of the classification page: builds the form from
// the algorithm descriptions, sends one evaluation per click, keeps the runs
// of the visit and lets the view draw the result and the comparison.

import { evaluateClassifier, fetchAlgorithms } from "./api-client.js";
import {
  METRICS,
  RunHistory,
  buildRequest,
  checkRequest,
  comparisonTraces,
  explainResult,
  formatRatio,
  toRunRows,
} from "./classification-model.js";
import { ClassificationView } from "./classification-view.js";

const QUESTIONS = {
  sensitivity: "Of the countries that did cut TB by the threshold, how many does the model find?",
  specificity: "Of the other countries, how many are correctly left out?",
  precision: "Of the countries the model flags, how many really cut TB that much?",
  npv: "Of the countries not flagged, how many really did not?",
  accuracy: "How many countries are classified correctly?",
};

class ClassificationPage {
  constructor(view) {
    this.view = view;
    this.algorithms = [];
    this.history = new RunHistory();
  }

  async start() {
    this.algorithms = await fetchAlgorithms();
    // The baseline comes first: run it before the real models.
    this.view.renderAlgorithms(this.algorithms, this.algorithms[0].key);
    this.view.renderParameters(this.algorithms[0]);
    this.view.showHoldoutSettings(this.view.validationSelect.value === "holdout");
    this.listen();
    this.view.showStatus("Choose the settings and run an evaluation, starting with the baseline.");
  }

  listen() {
    const { view } = this;
    view.algorithmSelect.addEventListener("change", () =>
      view.renderParameters(this.algorithm(view.algorithmSelect.value)),
    );
    view.validationSelect.addEventListener("change", () =>
      view.showHoldoutSettings(view.validationSelect.value === "holdout"),
    );
    view.form.addEventListener("submit", (event) => {
      event.preventDefault();
      this.run();
    });
    view.runsTable.addEventListener("change", (event) => {
      this.history.toggle(Number(event.target.value), event.target.checked);
      view.renderChart(comparisonTraces(this.history));
    });
  }

  algorithm(key) {
    return this.algorithms.find((algorithm) => algorithm.key === key);
  }

  async run() {
    const form = this.view.readForm();
    const algorithm = this.algorithm(form.algorithmKey);
    const request = buildRequest(form, algorithm);
    const problem = checkRequest(request, algorithm);
    if (problem) {
      this.view.showStatus(problem, { isError: true });
      return;
    }
    this.view.setBusy(true);
    this.view.showStatus(request.validation === "loo" ? "Running leave-one-out…" : "Running…");
    let result;
    try {
      result = await evaluateClassifier(request);
    } catch (error) {
      this.view.showStatus(`Could not run the evaluation: ${error.message}`, { isError: true });
      return;
    } finally {
      this.view.setBusy(false);
    }
    const run = this.history.add(request, algorithm.label, result);
    const metricRows = METRICS.map(([key, label]) => ({
      label,
      value: formatRatio(result.metrics[key]),
      question: QUESTIONS[key],
    }));
    this.view.renderResult(
      `Run #${run.id}: ${algorithm.label}, ${result.n_evaluated} countries evaluated in ${result.duration_ms} ms`,
      result.metrics,
      metricRows,
      explainResult(run, this.history.baselineFor(run)),
      result.predictions,
    );
    this.view.renderRuns(toRunRows(this.history), METRICS.map(([, label]) => label));
    this.view.renderChart(comparisonTraces(this.history));
    this.view.showStatus("");
  }
}

const view = new ClassificationView(document.querySelector("#classification"));
new ClassificationPage(view).start().catch((error) => {
  view.showStatus(`Could not load the page: ${error.message}`, { isError: true });
});
