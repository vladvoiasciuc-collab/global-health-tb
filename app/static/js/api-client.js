// Data access layer (client): the only module that talks to the REST API.
// Each function issues one request (GET, or POST for an evaluation) and
// resolves to the parsed JSON body.

const API_ROOT = "/api";

export class ApiError extends Error {
  constructor(status, detail) {
    super(detail);
    this.status = status;
  }
}

async function getJson(path, params = new URLSearchParams(), signal = undefined) {
  const query = params.toString();
  const url = query ? `${API_ROOT}${path}?${query}` : `${API_ROOT}${path}`;
  const response = await fetch(url, { headers: { Accept: "application/json" }, signal });
  if (!response.ok) {
    throw new ApiError(response.status, await errorDetail(response));
  }
  return response.json();
}

async function postJson(path, body) {
  const response = await fetch(`${API_ROOT}${path}`, {
    method: "POST",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    throw new ApiError(response.status, await errorDetail(response));
  }
  return response.json();
}

async function errorDetail(response) {
  try {
    const body = await response.json();
    // FastAPI sends {"detail": "..."} for our errors and a list for 422
    // validation errors.
    return typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
  } catch {
    return response.statusText;
  }
}

export function fetchRegions() {
  return getJson("/regions");
}

export function fetchCountries(region) {
  const params = new URLSearchParams();
  if (region) {
    params.set("region", region);
  }
  return getJson("/countries", params);
}

export function fetchIndicators() {
  return getJson("/indicators");
}

/**
 * @param {{indicatorCode: string, countryIso3s: string[], firstYear: number,
 *          lastYear: number, periodYears: number}} query
 * @param {AbortSignal} signal lets the caller cancel a request it no longer needs.
 */
export function fetchPeriodAverages(query, signal) {
  const params = new URLSearchParams({
    first_year: String(query.firstYear),
    last_year: String(query.lastYear),
    period_years: String(query.periodYears),
  });
  for (const iso3 of query.countryIso3s) {
    params.append("country", iso3);
  }
  const code = encodeURIComponent(query.indicatorCode);
  return getJson(`/indicators/${code}/period-averages`, params, signal);
}

/**
 * The OLS trend of one indicator per country (lab 5).
 * @param {{indicatorCode: string, countryIso3s: string[], firstYear: number, lastYear: number}} query
 * @param {AbortSignal} signal
 */
export function fetchTrends(query, signal) {
  const params = new URLSearchParams({
    indicator: query.indicatorCode,
    first_year: String(query.firstYear),
    last_year: String(query.lastYear),
  });
  for (const iso3 of query.countryIso3s) {
    params.append("country", iso3);
  }
  return getJson("/analysis/trends", params, signal);
}

/** The classification algorithms with the description of their parameters (lab 5). */
export function fetchAlgorithms() {
  return getJson("/ml/algorithms");
}

/** Runs one classification evaluation; ``request`` is the JSON body. */
export function evaluateClassifier(request) {
  return postJson("/ml/classification/evaluations", request);
}
