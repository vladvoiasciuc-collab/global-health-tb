// Presentation layer (client): the form, the result table, the Plotly figure
// and the explanations of the analysis page. It only renders what it is
// given; it never fetches or decides anything. Text is set with textContent,
// never innerHTML, so API data cannot inject markup.

/* global Plotly */

const PLOT_CONFIG = { responsive: true, displaylogo: false };

export class AnalysisView {
  constructor(root) {
    this.form = root.querySelector("#trend-form");
    this.indicatorSelect = root.querySelector("#trend-indicator");
    this.regionSelect = root.querySelector("#trend-region");
    this.firstYearInput = root.querySelector("#trend-first-year");
    this.lastYearInput = root.querySelector("#trend-last-year");
    this.preCovidButton = root.querySelector("#trend-pre-covid");
    this.countrySummary = root.querySelector("#trend-country-summary");
    this.countryList = root.querySelector("#trend-country-list");
    this.status = root.querySelector("#trend-status");
    this.table = root.querySelector("#trend-table");
    this.figure = root.querySelector("#trend-figure");
    this.explanations = root.querySelector("#trend-explanations");
    this.result = root.querySelector("#trend-result");
  }

  renderIndicators(indicators, selectedCode) {
    replaceOptions(
      this.indicatorSelect,
      indicators.map((indicator) => [indicator.code, indicator.name]),
      selectedCode,
    );
  }

  renderRegions(regions, selectedRegion) {
    replaceOptions(
      this.regionSelect,
      [["", "All regions"], ...regions.map((region) => [region, region])],
      selectedRegion,
    );
  }

  setYears(firstYear, lastYear) {
    this.firstYearInput.value = String(firstYear);
    this.lastYearInput.value = String(lastYear);
  }

  get years() {
    return {
      firstYear: Number(this.firstYearInput.value),
      lastYear: Number(this.lastYearInput.value),
    };
  }

  /** Checkboxes for ``countries``; unticked ones are disabled when ``canSelectMore`` is false. */
  renderCountries(countries, selectedIso3s, canSelectMore) {
    const selected = new Set(selectedIso3s);
    this.countryList.replaceChildren(
      ...countries.map((country) => {
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.value = country.iso3;
        checkbox.checked = selected.has(country.iso3);
        checkbox.disabled = !checkbox.checked && !canSelectMore;
        const label = document.createElement("label");
        label.append(checkbox, ` ${country.name}`);
        const item = document.createElement("li");
        item.append(label);
        return item;
      }),
    );
    this.countrySummary.textContent =
      selected.size === 0 ? "Choose countries" : `${selected.size} selected`;
  }

  showStatus(message, { isError = false } = {}) {
    this.status.textContent = message;
    this.status.classList.toggle("error", isError);
  }

  clearResults() {
    this.result.hidden = true;
    this.table.replaceChildren();
    this.explanations.replaceChildren();
    if (typeof Plotly !== "undefined") {
      Plotly.purge(this.figure);
    }
  }

  renderTrendTable(rows) {
    const headers = [
      ["Country", ""],
      ["Years (n)", ""],
      ["Slope per year", "number"],
      ["95% confidence interval", "number"],
      ["p-value", "number"],
      ["R²", "number"],
      ["Reading", ""],
    ];
    const headRow = document.createElement("tr");
    for (const [label, className] of headers) {
      const cell = document.createElement("th");
      cell.scope = "col";
      cell.className = className;
      cell.textContent = label;
      headRow.append(cell);
    }
    const head = document.createElement("thead");
    head.append(headRow);

    const body = document.createElement("tbody");
    for (const row of rows) {
      const tableRow = document.createElement("tr");
      const cells = [
        [row.country, ""],
        [row.years, ""],
        [row.slope, "number"],
        [row.interval, "number"],
        [row.pValue, "number"],
        [row.rSquared, "number"],
        [row.reading, `reading ${row.reading.replaceAll(" ", "-")}`],
      ];
      for (const [text, className] of cells) {
        const cell = document.createElement("td");
        cell.className = className;
        cell.textContent = text;
        tableRow.append(cell);
      }
      body.append(tableRow);
    }
    this.table.replaceChildren(head, body);
    this.result.hidden = false;
  }

  /** The figure was built on the server with plotly.py; draw it as it is. */
  renderFigure(figure) {
    Plotly.react(this.figure, figure.data, figure.layout, PLOT_CONFIG);
  }

  renderExplanations(sentences) {
    this.explanations.replaceChildren(
      ...sentences.map((sentence) => {
        const item = document.createElement("li");
        item.textContent = sentence;
        return item;
      }),
    );
  }
}

function replaceOptions(select, pairs, selectedValue) {
  select.replaceChildren(
    ...pairs.map(([value, label]) => {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = label;
      option.selected = value === selectedValue;
      return option;
    }),
  );
}
