"""Service layer: classify countries by how much their TB incidence fell (lab 5).

The cases are countries. The question: from what a country looked like at
the start (2000-2004), can we tell whether its TB incidence fell by at least
a threshold (30% by default) by 2015-2019? With start and end the mean TB
incidence of the two periods, the target is

    y = 1 if (end - start) / start <= -threshold / 100, else 0.

The features X are TB treatment success, HIV prevalence, health expenditure
(% of GDP) and log10 of GDP per capita, averaged over the start period only,
so no information from the future leaks in. Start TB incidence itself is
not a feature: the target is computed from it.

One evaluation uses one of the validation methods of the course:
- hold-out: one train/test split;
- leave-one-out (LOO): every country, predicted by a model trained on all
  the others.
"""

from enum import StrEnum
from time import perf_counter
from typing import NamedTuple

import numpy as np
import pandas as pd
from sklearn.model_selection import LeaveOneOut, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline

from app.domain import (
    ClassificationRequest,
    ClassificationResult,
    CountryPrediction,
    ImputerStrategy,
    Validation,
)
from app.errors import InvalidQueryError, UnknownAlgorithmError
from app.ml.algorithms import ALGORITHMS, Algorithm, build_pipeline
from app.ml.metrics import binary_metrics
from app.repositories.analysis_repository import AnalysisRepository

TB_INCIDENCE_CODE = "MDG_0000000020"  # TB incidence per 100 000, WHO
GDP_PER_CAPITA_CODE = "NY.GDP.PCAP.CD"
# The features are averaged over the start period; the target compares the
# mean TB incidence of the end period with that of the start period.
START_PERIOD = (2000, 2004)
END_PERIOD = (2015, 2019)
FEATURES = {  # code -> label shown on the page
    "SH.TBS.CURE.ZS": "TB treatment success rate (% of new cases)",
    "SH.DYN.AIDS.ZS": "HIV prevalence (% of ages 15-49)",
    "SH.XPD.CHEX.GD.ZS": "Health expenditure (% of GDP)",
    GDP_PER_CAPITA_CODE: "GDP per capita (log10 of current US$)",
}
# GDP per capita goes from a few hundred to more than 100 000 US$; in log10
# one unit means ten times richer, so a few rich countries do not decide the
# distances.
LOG10_FEATURES = {GDP_PER_CAPITA_CODE}
# The threshold: the fall of TB incidence, in % of the start value; 30%
# splits the countries about in half.
DEFAULT_THRESHOLD = 30.0
MIN_THRESHOLD = 1.0
MAX_THRESHOLD = 99.0
# Hold-out: the share of the countries kept for the test.
DEFAULT_TEST_SIZE = 0.2
MIN_TEST_SIZE = 0.1
MAX_TEST_SIZE = 0.5
DEFAULT_RANDOM_STATE = 42  # any fixed number gives the same split on every run
NUMBER_OF_CLASSES = 2  # fell by at least the threshold, or not
PERCENT = 100
MILLISECONDS_PER_SECOND = 1000


class _Outcome(NamedTuple):
    """What one validation method gives back: the real class of each
    evaluated country and the predicted class."""

    actual: pd.Series
    predicted: np.ndarray


class ClassificationService:
    def __init__(self, repository: AnalysisRepository) -> None:
        self._repository = repository

    def algorithms(self) -> tuple[Algorithm, ...]:
        return tuple(ALGORITHMS.values())

    def evaluate(self, request: ClassificationRequest) -> ClassificationResult:
        """Runs one evaluation; raises UnknownAlgorithmError or InvalidQueryError."""
        algorithm = ALGORITHMS.get(request.algorithm)
        if algorithm is None:
            raise UnknownAlgorithmError(f"unknown algorithm {request.algorithm!r}")
        parameters = algorithm.parse(request.parameters)
        _validate(request)
        X, y, names = self.dataset(request)
        pipeline = build_pipeline(
            algorithm,
            parameters,
            imputer_strategy=request.imputer_strategy,
            scale=request.scale,
        )

        started = perf_counter()
        if request.validation == Validation.HOLDOUT:
            outcome = _holdout(pipeline, X, y, request)
        else:  # Validation.LOO
            outcome = _leave_one_out(pipeline, X, y)
        duration_ms = round((perf_counter() - started) * MILLISECONDS_PER_SECOND)

        return ClassificationResult(
            algorithm=algorithm.key,
            parameters=parameters,
            validation=request.validation,
            n_countries=len(y),
            n_positive=int(y.sum()),
            n_evaluated=len(outcome.actual),
            metrics=binary_metrics(outcome.actual, outcome.predicted),
            predictions=tuple(
                CountryPrediction(iso3, names[iso3], int(actual), int(predicted))
                for iso3, actual, predicted in zip(
                    outcome.actual.index, outcome.actual, outcome.predicted
                )
            ),
            duration_ms=duration_ms,
        )

    def dataset(
        self, request: ClassificationRequest
    ) -> tuple[pd.DataFrame, pd.Series, dict[str, str]]:
        """Features X, target y (1 = TB incidence fell by at least the
        threshold) and the country names, all indexed by ISO3 code.

        Countries without the target (no TB incidence in one of the periods)
        are dropped: there is nothing to learn from or to check against.
        Countries with some missing features are kept: the imputer of the
        pipeline fills them. Imputing here, before the split, would use the
        test countries too (a quiet leakage).
        """
        feature_codes = _feature_codes(request)
        start = self._period_table((*feature_codes, TB_INCIDENCE_CODE), START_PERIOD)
        end = self._period_table((TB_INCIDENCE_CODE,), END_PERIOD)
        start_tb = start[TB_INCIDENCE_CODE].where(start[TB_INCIDENCE_CODE] > 0)
        relative_change = (end[TB_INCIDENCE_CODE] - start_tb) / start_tb
        countries = start.assign(change=relative_change).dropna(subset=["change"])

        X = countries[list(feature_codes)].copy()
        for code in LOG10_FEATURES & set(X.columns):
            X[code] = np.log10(X[code].where(X[code] > 0))
        y = (countries["change"] <= -request.threshold / PERCENT).astype(int)
        names = countries["country_name"].to_dict()
        if y.nunique() < NUMBER_OF_CLASSES:
            raise InvalidQueryError(f"threshold {request.threshold:g}% leaves only one class")
        return X, y, names

    def _period_table(self, codes: tuple[str, ...], period: tuple[int, int]) -> pd.DataFrame:
        """The country names and the given indicators, averaged over the
        period, one row per country indexed by ISO3 code (NaN when missing)."""
        first_year, last_year = period
        rows = self._repository.country_means(codes, first_year, last_year)
        long = pd.DataFrame(
            rows, columns=["country_iso3", "country_name", "indicator_code", "value"]
        )
        wide = long.pivot(index="country_iso3", columns="indicator_code", values="value")
        names = long.drop_duplicates("country_iso3").set_index("country_iso3")["country_name"]
        return wide.reindex(columns=list(codes)).assign(country_name=names)


# --- the validation methods: each returns an _Outcome --------------------------


def _holdout(
    pipeline: Pipeline, X: pd.DataFrame, y: pd.Series, request: ClassificationRequest
) -> _Outcome:
    """One split: train on most countries, predict the others."""
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=request.test_size,
        random_state=request.random_state,
        stratify=y if request.stratify else None,
    )
    pipeline.fit(X_train, y_train)
    return _Outcome(actual=y_test, predicted=pipeline.predict(X_test))


def _leave_one_out(pipeline: Pipeline, X: pd.DataFrame, y: pd.Series) -> _Outcome:
    """Every country, predicted by a model trained on all the others."""
    predicted = cross_val_predict(pipeline, X, y, cv=LeaveOneOut())
    return _Outcome(actual=y, predicted=predicted)


# --- the request -----------------------------------------------------------------


def _feature_codes(request: ClassificationRequest) -> tuple[str, ...]:
    """Each requested feature once, in the order asked."""
    return tuple(dict.fromkeys(request.feature_codes))


def _validate(request: ClassificationRequest) -> None:
    """All the checks of the request, before any data is read (the REST layer
    already checked the shape and the fixed ranges)."""
    if not request.feature_codes:
        raise InvalidQueryError("choose at least one feature")
    unknown = [code for code in request.feature_codes if code not in FEATURES]
    if unknown:
        raise InvalidQueryError(f"unknown features: {', '.join(unknown)}")
    if not MIN_THRESHOLD <= request.threshold <= MAX_THRESHOLD:
        raise InvalidQueryError(
            f"threshold must be between {MIN_THRESHOLD:g} and {MAX_THRESHOLD:g} (%)"
        )
    _check_choice("validation", request.validation, Validation)
    _check_choice("imputer_strategy", request.imputer_strategy, ImputerStrategy)
    if request.validation == Validation.HOLDOUT and not (
        MIN_TEST_SIZE <= request.test_size <= MAX_TEST_SIZE
    ):
        raise InvalidQueryError(f"test_size must be between {MIN_TEST_SIZE} and {MAX_TEST_SIZE}")


def _check_choice(name: str, value: str, choices: type[StrEnum]) -> None:
    if value not in choices:
        raise InvalidQueryError(f"{name} must be one of: {', '.join(choices)}")
