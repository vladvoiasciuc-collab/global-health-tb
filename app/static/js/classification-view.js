// Presentation layer (client) of the classification page: the inputs built
// from the parameter descriptions, the result, the runs and their chart.
// It only renders what it is given; it never fetches or decides anything.
// Text is set with textContent, never innerHTML.

/* global Plotly */

const PLOT_CONFIG = { responsive: true, displaylogo: false };
const COLORS = ["#e67e22", "#555555", "#2c7fb8", "#27ae60", "#c0392b", "#8e44ad", "#b7950b", "#16a085"];
const COMPARISON_LAYOUT = {
  height: 380,
  barmode: "group",
  margin: { l: 60, r: 20, t: 20, b: 60 },
  paper_bgcolor: "#ffffff",
  plot_bgcolor: "#ffffff",
  font: { family: "Verdana, Geneva, Tahoma, sans-serif", size: 12, color: "#333333" },
  colorway: COLORS,
  yaxis: { range: [0, 1], gridcolor: "#dddddd", title: { text: "value (0 to 1)" } },
  legend: { orientation: "h", y: -0.2 },
};

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) {
    node.textContent = text;
  }
  if (className) {
    node.className = className;
  }
  return node;
}

export class ClassificationView {
  constructor(root) {
    this.form = root.querySelector("#classification-form");
    this.algorithmSelect = root.querySelector("#algorithm");
    this.parameterBox = root.querySelector("#parameters");
    this.validationSelect = root.querySelector("#validation");
    this.holdoutBox = root.querySelector("#holdout-settings");
    this.testSizeInput = root.querySelector("#test-size");
    this.randomStateInput = root.querySelector("#random-state");
    this.stratifyInput = root.querySelector("#stratify");
    this.scaleInput = root.querySelector("#scale");
    this.imputerSelect = root.querySelector("#imputer");
    this.thresholdInput = root.querySelector("#threshold");
    this.featureList = root.querySelector("#features");
    this.status = root.querySelector("#classification-status");
    this.result = root.querySelector("#classification-result");
    this.summary = root.querySelector("#result-summary");
    this.matrix = root.querySelector("#confusion-matrix");
    this.metricsTable = root.querySelector("#metrics-table");
    this.explanations = root.querySelector("#result-explanations");
    this.predictions = root.querySelector("#predictions-table");
    this.runsBox = root.querySelector("#runs");
    this.runsTable = root.querySelector("#runs-table");
    this.chart = root.querySelector("#runs-chart");
  }

  renderAlgorithms(algorithms, selectedKey) {
    this.algorithmSelect.replaceChildren(
      ...algorithms.map((algorithm) => {
        const option = element("option", algorithm.label);
        option.value = algorithm.key;
        option.selected = algorithm.key === selectedKey;
        return option;
      }),
    );
  }

  /** One input per parameter, built from its description (kind, range, choices, help). */
  renderParameters(algorithm) {
    this.parameterBox.replaceChildren(
      ...algorithm.parameters.map((spec) => {
        const label = element("label", spec.label);
        let input;
        if (spec.kind === "choice") {
          input = document.createElement("select");
          for (const choice of spec.choices) {
            const option = element("option", choice);
            option.value = choice;
            option.selected = choice === spec.default;
            input.append(option);
          }
        } else {
          input = document.createElement("input");
          input.type = "number";
          input.step = spec.kind === "int" ? "1" : "any";
          if (spec.minimum !== null) input.min = String(spec.minimum);
          if (spec.maximum !== null) input.max = String(spec.maximum);
          input.value = String(spec.default);
        }
        input.name = spec.name;
        input.dataset.parameter = spec.name;
        label.append(input, element("small", spec.help, "help"));
        return label;
      }),
    );
  }

  showHoldoutSettings(visible) {
    this.holdoutBox.hidden = !visible;
  }

  /** The form values, as strings and booleans; the model converts them. */
  readForm() {
    const parameters = {};
    for (const input of this.parameterBox.querySelectorAll("[data-parameter]")) {
      parameters[input.dataset.parameter] = input.value;
    }
    return {
      algorithmKey: this.algorithmSelect.value,
      parameters,
      validation: this.validationSelect.value,
      testSize: this.testSizeInput.value,
      randomState: this.randomStateInput.value,
      stratify: this.stratifyInput.checked,
      scale: this.scaleInput.checked,
      imputerStrategy: this.imputerSelect.value,
      threshold: this.thresholdInput.value,
      featureCodes: [...this.featureList.querySelectorAll("input:checked")].map((box) => box.value),
    };
  }

  showStatus(message, { isError = false } = {}) {
    this.status.textContent = message;
    this.status.classList.toggle("error", isError);
  }

  setBusy(busy) {
    for (const button of this.form.querySelectorAll("button")) {
      button.disabled = busy;
    }
  }

  renderResult(title, metrics, metricRows, sentences, predictions) {
    this.summary.textContent = title;
    this.renderMatrix(metrics);
    this.renderMetrics(metricRows);
    this.explanations.replaceChildren(...sentences.map((sentence) => element("li", sentence)));
    this.renderPredictions(predictions);
    this.result.hidden = false;
  }

  renderMatrix(m) {
    const head = element("thead");
    const headRow = element("tr");
    headRow.append(element("th", ""), element("th", "Predicted: fell ≥ threshold"), element("th", "Predicted: did not"));
    head.append(headRow);
    const body = element("tbody");
    const row = (label, first, second) => {
      const tableRow = element("tr");
      tableRow.append(element("th", label), first, second);
      return tableRow;
    };
    body.append(
      row("Actual: fell ≥ threshold", element("td", `TP = ${m.tp}`, "number good"), element("td", `FN = ${m.fn}`, "number bad")),
      row("Actual: did not", element("td", `FP = ${m.fp}`, "number bad"), element("td", `TN = ${m.tn}`, "number good")),
    );
    this.matrix.replaceChildren(head, body);
  }

  renderMetrics(rows) {
    const head = element("thead");
    const headRow = element("tr");
    headRow.append(element("th", "Metric"), element("th", "Value", "number"), element("th", "Question it answers"));
    head.append(headRow);
    const body = element("tbody");
    for (const row of rows) {
      const tableRow = element("tr");
      tableRow.append(element("td", row.label), element("td", row.value, "number"), element("td", row.question));
      body.append(tableRow);
    }
    this.metricsTable.replaceChildren(head, body);
  }

  renderPredictions(predictions) {
    const head = element("thead");
    const headRow = element("tr");
    headRow.append(element("th", "Country"), element("th", "Actual"), element("th", "Predicted"), element("th", ""));
    head.append(headRow);
    const body = element("tbody");
    const word = (value) => (value === 1 ? "fell ≥ threshold" : "did not");
    for (const prediction of predictions) {
      const tableRow = element("tr");
      const right = prediction.actual === prediction.predicted;
      tableRow.append(
        element("td", prediction.country_name),
        element("td", word(prediction.actual)),
        element("td", word(prediction.predicted)),
        element("td", right ? "correct" : "wrong", right ? "good" : "bad"),
      );
      body.append(tableRow);
    }
    this.predictions.replaceChildren(head, body);
  }

  /** The runs of this visit; the checkbox leaves a run out of the chart. */
  renderRuns(rows, metricLabels) {
    const head = element("thead");
    const headRow = element("tr");
    headRow.append(element("th", "Chart"), element("th", "Run"), element("th", "Changed from the previous run"));
    for (const label of metricLabels) {
      headRow.append(element("th", label, "number"));
    }
    head.append(headRow);
    const body = element("tbody");
    for (const row of rows) {
      const tableRow = element("tr");
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = row.shown;
      checkbox.value = String(row.id);
      const cell = element("td");
      cell.append(checkbox);
      tableRow.append(cell, element("td", row.label), element("td", row.changes));
      for (const value of row.metrics) {
        tableRow.append(element("td", value, "number"));
      }
      body.append(tableRow);
    }
    this.runsTable.replaceChildren(head, body);
    this.runsBox.hidden = rows.length === 0;
  }

  renderChart(traces) {
    if (traces.length === 0) {
      Plotly.purge(this.chart);
      return;
    }
    Plotly.react(this.chart, traces, COMPARISON_LAYOUT, PLOT_CONFIG);
  }
}
