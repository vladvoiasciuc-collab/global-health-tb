// Model (client) of the classification page: the request built from the
// form values, the runs of this visit and how they differ, the formats of
// the metrics. No DOM, no fetch.

export const METRICS = [
  ["sensitivity", "Sensitivity"],
  ["specificity", "Specificity"],
  ["precision", "Precision (PPV)"],
  ["npv", "NPV"],
  ["accuracy", "Accuracy"],
];

const VALIDATION_LABELS = { holdout: "hold-out", loo: "leave-one-out" };
const MISSING = "—";

/** A parameter's input value converted to what the API expects. */
export function parseParameter(spec, raw) {
  if (spec.kind === "choice") {
    return raw;
  }
  return Number(raw);
}

/**
 * The JSON body of POST /api/ml/classification/evaluations.
 * @param {object} form the values read by the view
 * @param {object} algorithm the chosen algorithm, with its parameter specs
 */
export function buildRequest(form, algorithm) {
  const parameters = {};
  for (const spec of algorithm.parameters) {
    parameters[spec.name] = parseParameter(spec, form.parameters[spec.name]);
  }
  return {
    algorithm: algorithm.key,
    parameters,
    feature_codes: form.featureCodes,
    threshold: Number(form.threshold),
    scale: form.scale,
    imputer_strategy: form.imputerStrategy,
    validation: form.validation,
    test_size: Number(form.testSize),
    random_state: Number(form.randomState),
    stratify: form.stratify,
  };
}

/** A problem to show instead of sending the request, or null. */
export function checkRequest(request, algorithm) {
  if (request.feature_codes.length === 0) {
    return "Choose at least one feature.";
  }
  for (const spec of algorithm.parameters) {
    const value = request.parameters[spec.name];
    if (spec.kind === "choice") {
      continue;
    }
    if (!Number.isFinite(value)) {
      return `${spec.label} must be a number.`;
    }
    if (spec.kind === "int" && !Number.isInteger(value)) {
      return `${spec.label} must be a whole number.`;
    }
    if ((spec.minimum !== null && value < spec.minimum) || (spec.maximum !== null && value > spec.maximum)) {
      return `${spec.label} must be between ${spec.minimum} and ${spec.maximum}.`;
    }
  }
  return null;
}

/** The settings of a request as [name, text] pairs, for comparing two runs. */
function settingsOf(request, algorithmLabel) {
  const pairs = [["algorithm", algorithmLabel]];
  for (const [name, value] of Object.entries(request.parameters)) {
    pairs.push([name, String(value)]);
  }
  pairs.push(
    ["validation", VALIDATION_LABELS[request.validation] ?? request.validation],
    ["features", `${request.feature_codes.length} of 4`],
    ["threshold", `${request.threshold}%`],
    ["scale", request.scale ? "yes" : "no"],
    ["imputer", request.imputer_strategy],
  );
  if (request.validation === "holdout") {
    pairs.push(
      ["test size", String(request.test_size)],
      ["random state", String(request.random_state)],
      ["stratify", request.stratify ? "yes" : "no"],
    );
  }
  return pairs;
}

/** What changed from the previous run, in words ("first run" for the first). */
export function changedSettings(previous, current) {
  if (!previous) {
    return "first run";
  }
  const before = new Map(previous.settings);
  // A new algorithm has other parameters: name the algorithm, not each parameter.
  const newAlgorithm = before.get("algorithm") !== new Map(current.settings).get("algorithm");
  const parameterNames = new Set([
    ...Object.keys(previous.request.parameters),
    ...Object.keys(current.request.parameters),
  ]);
  const changes = current.settings
    .filter(([name]) => !(newAlgorithm && parameterNames.has(name)))
    .filter(([name, value]) => before.get(name) !== value)
    .map(([name, value]) => `${name}: ${before.get(name) ?? MISSING} → ${value}`);
  return changes.length ? changes.join("; ") : "same settings";
}

/** The runs of this visit, in order; each can be left out of the chart. */
export class RunHistory {
  constructor() {
    this.runs = [];
  }

  add(request, algorithmLabel, result) {
    const run = {
      id: this.runs.length + 1,
      request,
      result,
      algorithmLabel,
      settings: settingsOf(request, algorithmLabel),
      shown: true,
    };
    run.changes = changedSettings(this.runs.at(-1), run);
    this.runs.push(run);
    return run;
  }

  toggle(id, shown) {
    const run = this.runs.find((candidate) => candidate.id === id);
    if (run) {
      run.shown = shown;
    }
  }

  /** The latest baseline run with the same validation as ``run``, if any. */
  baselineFor(run) {
    return this.runs
      .filter((other) => other.request.algorithm === "dummy" && other.request.validation === run.request.validation)
      .at(-1);
  }
}

export function formatRatio(value) {
  return value === null || value === undefined ? MISSING : value.toFixed(3);
}

export function runLabel(run) {
  const parameters = Object.entries(run.request.parameters)
    .map(([name, value]) => `${name}=${value}`)
    .join(", ");
  return `#${run.id} ${run.algorithmLabel} (${parameters}), ${VALIDATION_LABELS[run.request.validation]}`;
}

/** The rows of the runs table, every cell already a string. */
export function toRunRows(history) {
  return history.runs.map((run) => ({
    id: run.id,
    shown: run.shown,
    label: runLabel(run),
    changes: run.changes,
    metrics: METRICS.map(([key]) => formatRatio(run.result.metrics[key])),
  }));
}

/** Grouped bars: one trace per shown run, one bar per metric (missing = no bar). */
export function comparisonTraces(history) {
  return history.runs
    .filter((run) => run.shown)
    .map((run) => ({
      type: "bar",
      name: `#${run.id} ${run.algorithmLabel}`,
      x: METRICS.map(([, label]) => label),
      y: METRICS.map(([key]) => run.result.metrics[key]),
      hovertemplate: `${runLabel(run)}<br>%{x}: %{y:.3f}<extra></extra>`,
    }));
}

/** Plain-language sentences about one result, compared with the baseline. */
export function explainResult(run, baseline) {
  const { result } = run;
  const m = result.metrics;
  const positives = m.tp + m.fn;
  const negatives = m.tn + m.fp;
  const sentences = [
    `The data have ${result.n_countries} countries; ${result.n_positive} of them ` +
      `(${Math.round((100 * result.n_positive) / result.n_countries)}%) cut TB incidence by at least ` +
      `${run.request.threshold}% between 2000–2004 and 2015–2019.`,
    run.request.validation === "loo"
      ? `Leave-one-out: each of the ${result.n_evaluated} countries was predicted by a model trained on all the others.`
      : `Hold-out: the model learned from ${result.n_countries - result.n_evaluated} countries and was tested on the other ${result.n_evaluated}, which it had not seen.`,
    `Of the ${positives} tested countries that did cut TB by ${run.request.threshold}%, the model found ${m.tp} ` +
      `(sensitivity ${formatRatio(m.sensitivity)}); of the ${negatives} that did not, it correctly left out ${m.tn} ` +
      `(specificity ${formatRatio(m.specificity)}).`,
  ];
  if (run.request.algorithm === "dummy") {
    sentences.push(
      "This is the baseline: it learns nothing from the features and always predicts the same class. Any real model must beat its accuracy.",
    );
  } else if (baseline) {
    const difference = m.accuracy - baseline.result.metrics.accuracy;
    sentences.push(
      `The baseline (run #${baseline.id}, same validation) has accuracy ${formatRatio(baseline.result.metrics.accuracy)}; ` +
        `this model is ${difference >= 0 ? "better" : "worse"} by ${Math.abs(difference).toFixed(3)} ` +
        `(${Math.round(Math.abs(difference) * result.n_evaluated)} countries out of ${result.n_evaluated}).`,
    );
  } else {
    sentences.push("Run the baseline with the same validation to see whether this model is better than guessing the larger class.");
  }
  return sentences;
}
