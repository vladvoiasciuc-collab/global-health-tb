"""Service layer: statistics on the countries' indicator values (lab 5).

Trend over time (statsmodels): how fast did TB incidence fall in each
country? One straight line per country, value = intercept + slope x year,
fitted by ordinary least squares (OLS). The slope is the average change per
year; statsmodels also gives its 95% confidence interval and p-value, which
scikit-learn does not. No HTTP and no SQL here.
"""

import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.regression.linear_model import RegressionResultsWrapper

from app.domain import (
    CountryTrend,
    IndicatorInfo,
    SlopeEstimate,
    TrendQuery,
    Trends,
    YearValue,
)
from app.errors import InvalidQueryError, UnknownIndicatorError
from app.repositories.analysis_repository import AnalysisRepository

TB_INCIDENCE_CODE = "MDG_0000000020"  # TB incidence per 100 000, WHO
# Trends: the whole range this project covers by default; fitting the same
# countries up to 2019 shows whether the COVID-19 years bent the line.
TREND_FIRST_YEAR = 2000
TREND_LAST_YEAR = 2023
PRE_PANDEMIC_LAST_YEAR = 2019
# The countries of the lab 4 page, so the two pages can be compared.
DEFAULT_TREND_COUNTRIES = ("ROU", "MDA", "UKR", "POL", "FRA")
# A line through 2 points always fits perfectly; 3 is the least that says
# something.
MIN_YEARS_PER_TREND = 3
# The chart stays readable with up to 8 lines (one color each).
MAX_TREND_COUNTRIES = 8


class AnalysisService:
    def __init__(self, repository: AnalysisRepository) -> None:
        self._repository = repository

    def trends(self, query: TrendQuery) -> Trends:
        """One OLS line per country, in the repository's order (by name).
        Countries with fewer than MIN_YEARS_PER_TREND years are listed in
        ``skipped``. Raises InvalidQueryError or UnknownIndicatorError."""
        _validate_trend_query(query)
        indicator = self._indicator(query.indicator_code)

        yearly_values = self._repository.yearly_values(
            query.indicator_code, query.country_iso3s, query.first_year, query.last_year
        )
        values_by_country: dict[str, list[YearValue]] = {}
        for year_value in yearly_values:
            values_by_country.setdefault(year_value.country_iso3, []).append(year_value)

        return Trends(
            indicator=indicator,
            first_year=query.first_year,
            last_year=query.last_year,
            trends=tuple(
                _trend(tuple(country_values))
                for country_values in values_by_country.values()
                if len(country_values) >= MIN_YEARS_PER_TREND
            ),
            skipped=tuple(
                iso3
                for iso3 in query.country_iso3s
                if len(values_by_country.get(iso3, ())) < MIN_YEARS_PER_TREND
            ),
        )

    def _indicator(self, code: str) -> IndicatorInfo:
        indicator = self._repository.find_indicator(code)
        if indicator is None:
            raise UnknownIndicatorError(f"unknown indicator {code!r}")
        return indicator


def _validate_trend_query(query: TrendQuery) -> None:
    if query.first_year > query.last_year:
        raise InvalidQueryError(
            f"first_year {query.first_year} is after last_year {query.last_year}"
        )
    if query.last_year - query.first_year + 1 < MIN_YEARS_PER_TREND:
        raise InvalidQueryError(
            f"a trend needs at least {MIN_YEARS_PER_TREND} years, "
            f"got {query.first_year}–{query.last_year}"
        )
    if not query.country_iso3s:
        raise InvalidQueryError("choose at least one country")
    if len(query.country_iso3s) > MAX_TREND_COUNTRIES:
        raise InvalidQueryError(
            f"choose at most {MAX_TREND_COUNTRIES} countries, got {len(query.country_iso3s)}"
        )


def _trend(points: tuple[YearValue, ...]) -> CountryTrend:
    if len({point.value for point in points}) == 1:
        return _flat_trend(points)
    years_and_values = pd.DataFrame(
        {
            "year": [point.year for point in points],
            "value": [point.value for point in points],
        }
    )
    # Written as in R: statsmodels adds the intercept and names the
    # coefficients after the columns.
    fit = smf.ols("value ~ year", data=years_and_values).fit()
    return CountryTrend(
        country_iso3=points[0].country_iso3,
        country_name=points[0].country_name,
        n=len(points),
        first_year=min(point.year for point in points),
        last_year=max(point.year for point in points),
        slope=_coefficient(fit, "year"),
        intercept=float(fit.params["Intercept"]),
        r_squared=float(fit.rsquared),
        points=points,
    )


def _flat_trend(points: tuple[YearValue, ...]) -> CountryTrend:
    """The same value every year (some WHO series are constant): the slope is
    exactly 0 and nothing varies to explain. OLS would divide by zero here and
    give NaN, which JSON cannot carry."""
    return CountryTrend(
        country_iso3=points[0].country_iso3,
        country_name=points[0].country_name,
        n=len(points),
        first_year=min(point.year for point in points),
        last_year=max(point.year for point in points),
        slope=SlopeEstimate(value=0.0, ci_low=0.0, ci_high=0.0, p_value=1.0),
        intercept=points[0].value,
        r_squared=0.0,
        points=points,
    )


def _coefficient(fit: RegressionResultsWrapper, name: str) -> SlopeEstimate:
    ci_low, ci_high = fit.conf_int().loc[name]  # 95% by default
    return SlopeEstimate(
        value=float(fit.params[name]),
        ci_low=float(ci_low),
        ci_high=float(ci_high),
        p_value=float(fit.pvalues[name]),
    )
