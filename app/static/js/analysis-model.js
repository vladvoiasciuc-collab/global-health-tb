// Model (client): the defaults of the analysis page and the shaping of the
// API's answer into table rows and plain-language sentences. No DOM, no fetch.

export const DEFAULT_INDICATOR = "MDG_0000000020"; // TB incidence per 100 000
export const DEFAULT_REGION = "Europe & Central Asia";
// The lab 4 countries, so the two pages can be compared.
export const DEFAULT_COUNTRIES = ["ROU", "MDA", "UKR", "POL", "FRA"];
export const FIRST_YEAR = 2000;
export const LAST_YEAR = 2023;
// The last year before COVID-19: fitting up to it shows whether 2020–2023 bent the line.
export const PRE_PANDEMIC_LAST_YEAR = 2019;
export const MIN_YEAR = 2000;
export const MAX_YEAR = 2024;
// The server fits at most 8 countries (one chart color each).
export const MAX_SELECTED_COUNTRIES = 8;

export function defaultIndicator(indicators) {
  return indicators.some((indicator) => indicator.code === DEFAULT_INDICATOR)
    ? DEFAULT_INDICATOR
    : indicators[0]?.code ?? "";
}

export function defaultSelection(countries) {
  const available = new Set(countries.map((country) => country.iso3));
  return DEFAULT_COUNTRIES.filter((iso3) => available.has(iso3));
}

export function canSelectMore(selectedIso3s) {
  return selectedIso3s.length < MAX_SELECTED_COUNTRIES;
}

/** The years as numbers, or an error message the page shows instead of asking the API. */
export function checkYears(firstYear, lastYear) {
  if (!Number.isInteger(firstYear) || !Number.isInteger(lastYear)) {
    return "The years must be whole numbers.";
  }
  if (firstYear > lastYear) {
    return "The first year must not be after the last year.";
  }
  if (lastYear - firstYear < 2) {
    return "A trend needs at least 3 years.";
  }
  return null;
}

/** "decline", "rise" or "none": a clear direction only when the 95% interval excludes 0. */
export function direction(slope) {
  if (slope.ci_high < 0) {
    return "decline";
  }
  if (slope.ci_low > 0) {
    return "rise";
  }
  return "none";
}

const DIRECTION_LABELS = {
  decline: "clear decline",
  rise: "clear rise",
  none: "no clear trend",
};

export function formatNumber(value, digits = 2) {
  return value.toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function formatSigned(value, digits = 2) {
  return `${value > 0 ? "+" : ""}${formatNumber(value, digits)}`;
}

export function formatPValue(pValue) {
  return pValue < 0.001 ? "< 0.001" : formatNumber(pValue, 3);
}

/** The table: one row per fitted country, every cell already a string. */
export function toTrendTable(report) {
  return report.trends.map((trend) => ({
    country: trend.country_name,
    years: `${trend.n} (${trend.first_year}–${trend.last_year})`,
    slope: formatSigned(trend.slope.value),
    interval: `${formatSigned(trend.slope.ci_low)} to ${formatSigned(trend.slope.ci_high)}`,
    pValue: formatPValue(trend.slope.p_value),
    rSquared: formatNumber(trend.r_squared),
    reading: DIRECTION_LABELS[direction(trend.slope)],
  }));
}

/** The fitted value of a trend in one year. */
function fitted(trend, year) {
  return trend.intercept + trend.slope.value * year;
}

/** One sentence per country, for a reader who is not a statistician. */
export function explainTrends(report) {
  const unit = report.indicator.unit ? ` ${report.indicator.unit}` : "";
  return report.trends.map((trend) => {
    const slope = trend.slope;
    const clear = direction(slope) !== "none";
    const interval = `${formatSigned(slope.ci_low)} to ${formatSigned(slope.ci_high)}`;
    const line =
      `the fitted line goes ${slope.value < 0 ? "down" : "up"} by about ` +
      `${formatNumber(Math.abs(slope.value))}${unit} per year, from ` +
      `${formatNumber(fitted(trend, trend.first_year), 1)} in ${trend.first_year} to ` +
      `${formatNumber(fitted(trend, trend.last_year), 1)} in ${trend.last_year}`;
    const sure = clear
      ? `the 95% interval (${interval}) does not contain 0, so the ` +
        `${slope.value < 0 ? "decline" : "rise"} is clear (p ${slope.p_value < 0.001 ? "< 0.001" : `= ${formatNumber(slope.p_value, 3)}`})`
      : `but the 95% interval (${interval}) contains 0 (p = ${formatPValue(slope.p_value)}), ` +
        `so these data do not show a clear direction`;
    return (
      `${trend.country_name}: ${line}${clear ? "; " : ", "}${sure}. The line explains ` +
      `${Math.round(trend.r_squared * 100)}% of the year-to-year variation` +
      `${trend.r_squared < 0.5 ? ", so the values do not follow a straight line well" : ""}.`
    );
  });
}

/** Names of the chosen countries the server could not fit (fewer than 3 years). */
export function skippedNames(report, countries) {
  const names = new Map(countries.map((country) => [country.iso3, country.name]));
  return report.skipped.map((iso3) => names.get(iso3) ?? iso3);
}
