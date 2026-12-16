"""JSON shapes of the REST API (Pydantic DTOs), built from the service layer's types.

They are the API's public contract: renaming a field in a domain dataclass
or a column in the database must not silently change what clients receive.
Only from_domain() / from_option() change. Averages are sent as JSON numbers
(Pydantic would send a Decimal as a string), so a client can chart them as they are.
"""

from decimal import Decimal
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field

from app.domain import (
    BinaryMetrics,
    ClassificationRequest,
    ClassificationResult,
    CountryPrediction,
    CountryTrend,
    ImputerStrategy,
    IndicatorInfo,
    Option,
    ParameterValue,
    SlopeEstimate,
    Trends,
    Validation,
)
from app.ml.algorithms import Algorithm, ParameterSpec
from app.services.classification_service import (
    DEFAULT_RANDOM_STATE,
    DEFAULT_TEST_SIZE,
    DEFAULT_THRESHOLD,
    FEATURES,
    MAX_TEST_SIZE,
    MAX_THRESHOLD,
    MIN_TEST_SIZE,
    MIN_THRESHOLD,
)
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


# --- lab 5: machine learning --------------------------------------------------


class ParameterSpecResponse(BaseModel):
    name: str
    label: str
    kind: Literal["int", "float", "choice"]
    default: ParameterValue
    minimum: float | None
    maximum: float | None
    choices: list[str]
    help: str

    @classmethod
    def from_domain(cls, spec: ParameterSpec) -> "ParameterSpecResponse":
        return cls(
            name=spec.name,
            label=spec.label,
            kind=spec.kind,
            default=spec.default,
            minimum=spec.minimum,
            maximum=spec.maximum,
            choices=list(spec.choices),
            help=spec.help,
        )


class AlgorithmResponse(BaseModel):
    key: str
    label: str
    parameters: list[ParameterSpecResponse]

    @classmethod
    def from_domain(cls, algorithm: Algorithm) -> "AlgorithmResponse":
        return cls(
            key=algorithm.key,
            label=algorithm.label,
            parameters=[ParameterSpecResponse.from_domain(spec) for spec in algorithm.parameters],
        )


class ClassificationRequestBody(BaseModel):
    """The settings of one evaluation. Pydantic checks the shape and the
    fixed ranges here; the service checks what depends on the algorithm."""

    algorithm: str = Field(examples=["knn"])
    parameters: dict[str, ParameterValue] = Field(
        default_factory=dict, examples=[{"n_neighbors": 5}]
    )
    # All the features of the task, unless the body names some.
    feature_codes: list[str] = Field(default_factory=lambda: list(FEATURES))
    threshold: float = Field(
        DEFAULT_THRESHOLD,
        ge=MIN_THRESHOLD,
        le=MAX_THRESHOLD,
        description="fall of TB incidence, in % of the 2000-2004 mean, from which a country is positive",
    )
    scale: bool = True
    imputer_strategy: ImputerStrategy = ImputerStrategy.MEDIAN
    validation: Validation = Validation.HOLDOUT
    test_size: float = Field(DEFAULT_TEST_SIZE, ge=MIN_TEST_SIZE, le=MAX_TEST_SIZE)
    random_state: int = DEFAULT_RANDOM_STATE
    stratify: bool = True

    def to_domain(self) -> ClassificationRequest:
        return ClassificationRequest(
            algorithm=self.algorithm,
            parameters=self.parameters,
            feature_codes=tuple(self.feature_codes),
            threshold=self.threshold,
            scale=self.scale,
            imputer_strategy=self.imputer_strategy,
            validation=self.validation,
            test_size=self.test_size,
            random_state=self.random_state,
            stratify=self.stratify,
        )


class BinaryMetricsResponse(BaseModel):
    tp: int
    tn: int
    fp: int
    fn: int
    sensitivity: float | None
    specificity: float | None
    precision: float | None
    npv: float | None
    accuracy: float | None

    @classmethod
    def from_domain(cls, metrics: BinaryMetrics) -> "BinaryMetricsResponse":
        return cls(
            tp=metrics.tp,
            tn=metrics.tn,
            fp=metrics.fp,
            fn=metrics.fn,
            sensitivity=metrics.sensitivity,
            specificity=metrics.specificity,
            precision=metrics.precision,
            npv=metrics.npv,
            accuracy=metrics.accuracy,
        )


class CountryPredictionResponse(BaseModel):
    country_iso3: str
    country_name: str
    actual: int
    predicted: int

    @classmethod
    def from_domain(cls, prediction: CountryPrediction) -> "CountryPredictionResponse":
        return cls(
            country_iso3=prediction.country_iso3,
            country_name=prediction.country_name,
            actual=prediction.actual,
            predicted=prediction.predicted,
        )


class ClassificationResultResponse(BaseModel):
    algorithm: str
    parameters: dict[str, ParameterValue]
    validation: str
    n_countries: int
    n_positive: int
    n_evaluated: int
    metrics: BinaryMetricsResponse
    predictions: list[CountryPredictionResponse]
    duration_ms: int

    @classmethod
    def from_domain(cls, result: ClassificationResult) -> "ClassificationResultResponse":
        return cls(
            algorithm=result.algorithm,
            parameters=dict(result.parameters),
            validation=result.validation,
            n_countries=result.n_countries,
            n_positive=result.n_positive,
            n_evaluated=result.n_evaluated,
            metrics=BinaryMetricsResponse.from_domain(result.metrics),
            predictions=[CountryPredictionResponse.from_domain(p) for p in result.predictions],
            duration_ms=result.duration_ms,
        )


def _to_number(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None
