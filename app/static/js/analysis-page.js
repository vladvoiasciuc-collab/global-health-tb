// Page controller (client) of the analysis page: reads the form, asks the API
// for the trends, lets the model shape the answer and the view draw it.

import { fetchCountries, fetchIndicators, fetchRegions, fetchTrends } from "./api-client.js";
import {
  DEFAULT_REGION,
  FIRST_YEAR,
  LAST_YEAR,
  PRE_PANDEMIC_LAST_YEAR,
  canSelectMore,
  checkYears,
  defaultIndicator,
  defaultSelection,
  explainTrends,
  skippedNames,
  toTrendTable,
} from "./analysis-model.js";
import { AnalysisView } from "./analysis-view.js";

class AnalysisPage {
  constructor(view) {
    this.view = view;
    this.countries = [];
    this.selectedIso3s = [];
    this.pendingRequest = null;
  }

  async start() {
    const [indicators, regions] = await Promise.all([fetchIndicators(), fetchRegions()]);
    const region = regions.includes(DEFAULT_REGION) ? DEFAULT_REGION : "";
    this.view.renderIndicators(indicators, defaultIndicator(indicators));
    this.view.renderRegions(regions, region);
    this.view.setYears(FIRST_YEAR, LAST_YEAR);
    this.countries = await fetchCountries(region);
    this.selectedIso3s = defaultSelection(this.countries);
    this.renderCountries();
    this.listen();
    await this.runTrends();
  }

  listen() {
    const { view } = this;
    view.form.addEventListener("submit", (event) => {
      event.preventDefault();
      this.runTrends();
    });
    view.preCovidButton.addEventListener("click", () => {
      view.setYears(view.years.firstYear, PRE_PANDEMIC_LAST_YEAR);
      this.runTrends();
    });
    view.regionSelect.addEventListener("change", () => this.changeRegion());
    view.countryList.addEventListener("change", (event) => this.toggleCountry(event.target));
  }

  async changeRegion() {
    this.countries = await fetchCountries(this.view.regionSelect.value);
    // The ticked countries stay ticked, even outside the region shown.
    this.renderCountries();
  }

  toggleCountry(checkbox) {
    this.selectedIso3s = checkbox.checked
      ? [...this.selectedIso3s, checkbox.value]
      : this.selectedIso3s.filter((iso3) => iso3 !== checkbox.value);
    this.renderCountries();
  }

  renderCountries() {
    this.view.renderCountries(this.countries, this.selectedIso3s, canSelectMore(this.selectedIso3s));
  }

  async runTrends() {
    // Only the answer to the latest form may be drawn.
    this.pendingRequest?.abort();
    const { firstYear, lastYear } = this.view.years;
    const problem =
      this.selectedIso3s.length === 0 ? "Choose at least one country." : checkYears(firstYear, lastYear);
    if (problem) {
      this.view.clearResults();
      this.view.showStatus(problem, { isError: true });
      return;
    }

    const request = new AbortController();
    this.pendingRequest = request;
    this.view.showStatus("Fitting the lines…");
    let report;
    try {
      report = await fetchTrends(
        {
          indicatorCode: this.view.indicatorSelect.value,
          countryIso3s: this.selectedIso3s,
          firstYear,
          lastYear,
        },
        request.signal,
      );
    } catch (error) {
      if (error.name !== "AbortError") {
        this.view.clearResults();
        this.view.showStatus(`Could not run the analysis: ${error.message}`, { isError: true });
      }
      return;
    }
    this.view.renderTrendTable(toTrendTable(report));
    this.view.renderFigure(report.figure);
    this.view.renderExplanations(explainTrends(report));
    const skipped = skippedNames(report, this.countries);
    this.view.showStatus(
      skipped.length ? `Fewer than 3 years of data, not fitted: ${skipped.join(", ")}.` : "",
    );
  }
}

const view = new AnalysisView(document.querySelector("#analysis"));
new AnalysisPage(view).start().catch((error) => {
  view.showStatus(`Could not load the page: ${error.message}`, { isError: true });
});
