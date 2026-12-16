from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum, StrEnum


class Sex(str, Enum):
    MLE = "MLE"
    FML = "FML"
    BTSX = "BTSX"  # both sexes


@dataclass(frozen=True)
class ObservationCriteria:
    """Filters for observations. None means 'do not filter on this'."""
    country_iso3: str | None = None
    indicator_code: str | None = None
    region: str | None = None
    year_from: int | None = None
    year_to: int | None = None
    sex: Sex | None = None


@dataclass(frozen=True)
class ObservationListItem:
    """One row ready to be shown in the table."""
    country_name: str
    country_iso3: str
    region: str | None
    indicator_code: str
    indicator_name: str
    unit: str | None
    year: int
    sex: str
    value: Decimal | None


@dataclass(frozen=True)
class Option:
    value: str
    label: str


@dataclass(frozen=True)
class FilterOptions:
    countries: list[Option]
    indicators: list[Option]
    regions: list[Option]
    sexes: list[Option]


@dataclass(frozen=True)
class IndicatorInfo:
    code: str
    name: str
    unit: str | None


@dataclass(frozen=True)
class PeriodAverageQuery:
    """Which values to average: one indicator, some countries, and a year
    range split into periods of period_years (the last one may be shorter)."""
    indicator_code: str
    country_iso3s: tuple[str, ...]
    first_year: int
    last_year: int
    period_years: int


@dataclass(frozen=True)
class PeriodAverage:
    """The average of one country's values over the period starting at
    period_start, as computed by the database."""
    country_iso3: str
    country_name: str
    period_start: int
    average: Decimal
    observation_count: int


# --- lab 5: analyses ---------------------------------------------------------


@dataclass(frozen=True)
class YearValue:
    """One country's value of one indicator in one year."""
    country_iso3: str
    country_name: str
    year: int
    value: float


@dataclass(frozen=True)
class TrendQuery:
    """Which yearly values to fit: one indicator, some countries, a year range."""
    indicator_code: str
    country_iso3s: tuple[str, ...]
    first_year: int
    last_year: int


@dataclass(frozen=True)
class SlopeEstimate:
    """A regression slope with its 95% confidence interval and the p-value of
    the test 'the slope is 0'."""
    value: float
    ci_low: float
    ci_high: float
    p_value: float


@dataclass(frozen=True)
class CountryTrend:
    """The OLS line value = intercept + slope x year of one country."""
    country_iso3: str
    country_name: str
    n: int  # years with a value
    first_year: int
    last_year: int
    slope: SlopeEstimate  # change per year, in the indicator's unit
    intercept: float
    r_squared: float  # share of the yearly variation the line explains
    points: tuple[YearValue, ...]


@dataclass(frozen=True)
class Trends:
    indicator: IndicatorInfo
    first_year: int
    last_year: int
    trends: tuple[CountryTrend, ...]
    # ISO3 codes of the chosen countries with too few years for a line.
    skipped: tuple[str, ...]


# --- lab 5: machine learning ---------------------------------------------------

# A value of an algorithm parameter, e.g. k = 5 or kernel = "rbf".
ParameterValue = int | float | str


@dataclass(frozen=True)
class BinaryMetrics:
    """The confusion matrix and its ratios; None where a ratio would divide
    by zero (e.g. precision when nothing is predicted positive)."""
    tp: int
    tn: int
    fp: int
    fn: int
    sensitivity: float | None
    specificity: float | None
    precision: float | None
    npv: float | None
    accuracy: float | None


@dataclass(frozen=True)
class CountryMean:
    """The mean of one indicator for one country over a range of years."""
    country_iso3: str
    country_name: str
    indicator_code: str
    value: float


class Validation(StrEnum):
    """How a classifier is evaluated."""
    HOLDOUT = "holdout"  # one train/test split
    LOO = "loo"  # leave-one-out


class ImputerStrategy(StrEnum):
    """What fills in a missing feature: the median or the mean of the
    training countries."""
    MEDIAN = "median"
    MEAN = "mean"


@dataclass(frozen=True)
class ClassificationRequest:
    """The settings of one evaluation: the algorithm and its parameters, the
    data (features, threshold of the target) and the validation. No defaults
    here: the REST body fills them in from the classification service."""
    algorithm: str
    parameters: Mapping[str, ParameterValue]
    feature_codes: tuple[str, ...]
    # The fall of TB incidence, in % of its start value, from which a country
    # counts as positive (30 = fell by at least 30%).
    threshold: float
    scale: bool
    imputer_strategy: ImputerStrategy
    validation: Validation
    test_size: float  # hold-out only
    random_state: int
    stratify: bool  # hold-out only


@dataclass(frozen=True)
class CountryPrediction:
    country_iso3: str
    country_name: str
    actual: int
    predicted: int


@dataclass(frozen=True)
class ClassificationResult:
    algorithm: str
    parameters: Mapping[str, ParameterValue]
    validation: Validation
    n_countries: int  # in the dataset
    n_positive: int  # of them, how many fell by at least the threshold
    n_evaluated: int  # predicted by the validation (the test set for hold-out)
    metrics: BinaryMetrics
    predictions: tuple[CountryPrediction, ...]
    duration_ms: int
