"""JSON shapes of the REST API (Pydantic DTOs), built from the service layer's types.

They are the API's public contract: renaming a field in a domain dataclass
or a column in the database must not silently change what clients receive.
Only from_domain() / from_option() change. Averages are sent as JSON numbers
(Pydantic would send a Decimal as a string), so a client can chart them as they are.
"""

from decimal import Decimal
from typing import Annotated, Any

from pydantic import BaseModel, Field

from app.domain import CountryTrend, IndicatorInfo, Option, SlopeEstimate, Trends
from app.services.period_average_service import CountrySeries, Period, PeriodAverageReport


class CountryResponse(BaseModel):
    iso3: str
    name: str

    @classmethod
    def from_option(cls, option: Option) -> "CountryResponse":
        return cls(iso3=option.value, name=option.label)


class IndicatorResponse(BaseModel):
    code: str
    name: str

    @classmethod
    def from_option(cls, option: Option) -> "IndicatorResponse":
        return cls(code=option.value, name=option.label)


class IndicatorDetailResponse(BaseModel):
    code: str
    name: str
    unit: str | None

    @classmethod
    def from_domain(cls, indicator: IndicatorInfo) -> "IndicatorDetailResponse":
        return cls(code=indicator.code, name=indicator.name, unit=indicator.unit)


class PeriodResponse(BaseModel):
    start: int
    end: int
    label: str

    @classmethod
    def from_domain(cls, period: Period) -> "PeriodResponse":
        return cls(start=period.start, end=period.end, label=period.label)


class CountrySeriesResponse(BaseModel):
    country_iso3: str
    country_name: str
    averages: list[float | None]

    @classmethod
    def from_domain(cls, series: CountrySeries) -> "CountrySeriesResponse":
        return cls(
            country_iso3=series.country_iso3,
            country_name=series.country_name,
            averages=[_to_number(average) for average in series.averages],
        )


class PeriodAveragesResponse(BaseModel):
    indicator: IndicatorDetailResponse
    periods: list[PeriodResponse]
    series: list[CountrySeriesResponse]

    @classmethod
    def from_domain(cls, report: PeriodAverageReport) -> "PeriodAveragesResponse":
        return cls(
            indicator=IndicatorDetailResponse.from_domain(report.indicator),
            periods=[PeriodResponse.from_domain(p) for p in report.periods],
            series=[CountrySeriesResponse.from_domain(s) for s in report.series],
        )


# --- lab 5: analyses ----------------------------------------------------------

# A Plotly figure ({"data": [...], "layout": {...}}), drawn as it is by
# plotly.js; OpenAPI documents it only as an object.
PlotlyFigure = Annotated[dict[str, Any], Field(description="Plotly figure")]


class SlopeResponse(BaseModel):
    value: float
    ci_low: float  # 95% confidence interval
    ci_high: float
    p_value: float

    @classmethod
    def from_domain(cls, slope: SlopeEstimate) -> "SlopeResponse":
        return cls(
            value=slope.value, ci_low=slope.ci_low, ci_high=slope.ci_high, p_value=slope.p_value
        )


class CountryTrendResponse(BaseModel):
    country_iso3: str
    country_name: str
    n: int  # years with a value
    first_year: int
    last_year: int
    slope: SlopeResponse  # the change per year
    intercept: float
    r_squared: float

    @classmethod
    def from_domain(cls, trend: CountryTrend) -> "CountryTrendResponse":
        return cls(
            country_iso3=trend.country_iso3,
            country_name=trend.country_name,
            n=trend.n,
            first_year=trend.first_year,
            last_year=trend.last_year,
            slope=SlopeResponse.from_domain(trend.slope),
            intercept=trend.intercept,
            r_squared=trend.r_squared,
        )


class TrendsResponse(BaseModel):
    indicator: IndicatorDetailResponse
    first_year: int
    last_year: int
    trends: list[CountryTrendResponse]
    skipped: list[str]
    figure: PlotlyFigure

    @classmethod
    def from_domain(cls, trends: Trends, figure: dict[str, Any]) -> "TrendsResponse":
        return cls(
            indicator=IndicatorDetailResponse.from_domain(trends.indicator),
            first_year=trends.first_year,
            last_year=trends.last_year,
            trends=[CountryTrendResponse.from_domain(trend) for trend in trends.trends],
            skipped=list(trends.skipped),
            figure=figure,
        )


def _to_number(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None
