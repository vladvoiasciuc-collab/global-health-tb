"""ClassificationService on about 180 synthetic countries (no database)."""

import math

import pytest

from app.domain import ClassificationRequest, ImputerStrategy, Validation
from app.errors import InvalidQueryError, UnknownAlgorithmError
from app.services.classification_service import (
    DEFAULT_RANDOM_STATE,
    DEFAULT_TEST_SIZE,
    DEFAULT_THRESHOLD,
    END_PERIOD,
    FEATURES,
    START_PERIOD,
    TB_INCIDENCE_CODE,
    ClassificationService,
)
from tests.synthetic_countries import (
    HIV,
    N_COUNTRIES,
    NO_END_EVERY,
    NO_HIV_EVERY,
    SyntheticRepository,
    synthetic_countries,
)

# Countries left after dropping those without TB incidence at the end.
N_WITH_TARGET = N_COUNTRIES - N_COUNTRIES // NO_END_EVERY

# The defaults of the REST body, for a KNN run.
DEFAULT_SETTINGS = {
    "algorithm": "knn",
    "parameters": {},
    "feature_codes": tuple(FEATURES),
    "threshold": DEFAULT_THRESHOLD,
    "scale": True,
    "imputer_strategy": ImputerStrategy.MEDIAN,
    "validation": Validation.HOLDOUT,
    "test_size": DEFAULT_TEST_SIZE,
    "random_state": DEFAULT_RANDOM_STATE,
    "stratify": True,
}


@pytest.fixture(scope="module")
def service() -> ClassificationService:
    return ClassificationService(SyntheticRepository())


def _request(**settings) -> ClassificationRequest:
    return ClassificationRequest(**(DEFAULT_SETTINGS | settings))


def test_dataset_has_the_start_features_only(service: ClassificationService) -> None:
    X, y, names = service.dataset(_request())

    assert list(X.columns) == list(FEATURES)
    # Start TB incidence defines the target, so it is never a feature.
    assert TB_INCIDENCE_CODE not in X.columns
    assert len(X) == len(y) == N_WITH_TARGET
    assert set(y) == {0, 1}
    # GDP per capita enters as log10 (between 2.6 and 5 here).
    assert X["NY.GDP.PCAP.CD"].between(2.6, 5.0).all()
    # Missing features stay NaN: the pipeline imputes them, after the split.
    assert X[HIV].isna().sum() == math.ceil(N_COUNTRIES / NO_HIV_EVERY)
    assert names["C000"] == "Country 0"


def test_features_are_read_from_the_start_period_and_only_tb_from_the_end() -> None:
    repository = SyntheticRepository()
    ClassificationService(repository).dataset(_request())

    assert repository.calls == [
        ((*FEATURES, TB_INCIDENCE_CODE), *START_PERIOD),
        ((TB_INCIDENCE_CODE,), *END_PERIOD),
    ]


def test_countries_without_the_target_are_dropped(service: ClassificationService) -> None:
    X, _, _ = service.dataset(_request())
    assert "C029" not in X.index  # every 30th has no end value
    assert "C028" in X.index


@pytest.mark.parametrize("threshold", [30.0, 50.0])
def test_the_target_is_a_fall_of_at_least_the_threshold(threshold: float) -> None:
    rows = synthetic_countries()
    start = {r.country_iso3: r.value for r in rows[START_PERIOD] if r.indicator_code == TB_INCIDENCE_CODE}
    end = {r.country_iso3: r.value for r in rows[END_PERIOD]}
    expected = {iso3: int((end[iso3] - start[iso3]) / start[iso3] <= -threshold / 100) for iso3 in end}

    _, y, _ = ClassificationService(SyntheticRepository(rows)).dataset(_request(threshold=threshold))

    assert y.to_dict() == expected


def test_the_classes_are_about_balanced_at_30_percent(service: ClassificationService) -> None:
    _, y, _ = service.dataset(_request())
    assert 0.35 < y.mean() < 0.65


def test_the_baseline_predicts_the_larger_class(service: ClassificationService) -> None:
    result = service.evaluate(_request(algorithm="dummy", validation=Validation.LOO))
    larger_is_positive = result.n_positive > result.n_countries - result.n_positive

    predicted = {p.predicted for p in result.predictions}
    assert predicted == {int(larger_is_positive)}
    share = max(result.n_positive, result.n_countries - result.n_positive) / result.n_countries
    assert result.metrics.accuracy == pytest.approx(share)


@pytest.mark.parametrize(
    ("algorithm", "parameters"),
    [("knn", {"n_neighbors": 7}), ("svm", {"C": 1.0, "kernel": "rbf", "gamma": 0.1})],
)
def test_models_beat_the_baseline_under_leave_one_out(
    service: ClassificationService, algorithm: str, parameters: dict
) -> None:
    baseline = service.evaluate(_request(algorithm="dummy", validation=Validation.LOO))
    model = service.evaluate(
        _request(algorithm=algorithm, parameters=parameters, validation=Validation.LOO)
    )
    assert model.metrics.accuracy > baseline.metrics.accuracy + 0.15


def test_leave_one_out_predicts_every_country(service: ClassificationService) -> None:
    result = service.evaluate(_request(validation=Validation.LOO))
    metrics = result.metrics

    assert result.n_evaluated == result.n_countries == N_WITH_TARGET
    assert metrics.tp + metrics.tn + metrics.fp + metrics.fn == N_WITH_TARGET
    assert len(result.predictions) == N_WITH_TARGET


def test_hold_out_predicts_the_test_share(service: ClassificationService) -> None:
    result = service.evaluate(_request(test_size=0.25))
    assert result.n_evaluated == math.ceil(0.25 * N_WITH_TARGET)
    # The same random_state gives the same split and the same result.
    again = service.evaluate(_request(test_size=0.25))
    assert again.metrics == result.metrics


def test_the_checked_parameters_are_returned(service: ClassificationService) -> None:
    result = service.evaluate(_request(parameters={"n_neighbors": 3.0}))
    assert result.parameters == {"n_neighbors": 3, "weights": "uniform", "metric": "euclidean"}
    assert result.algorithm == "knn"
    assert result.validation == Validation.HOLDOUT


def test_one_feature_and_no_scaling_still_run(service: ClassificationService) -> None:
    result = service.evaluate(_request(feature_codes=(HIV,), scale=False))
    assert result.n_evaluated > 0


def test_an_unknown_algorithm_is_reported(service: ClassificationService) -> None:
    with pytest.raises(UnknownAlgorithmError):
        service.evaluate(_request(algorithm="forest"))


@pytest.mark.parametrize(
    "settings",
    [
        {"feature_codes": ()},
        {"feature_codes": ("MDG_0000000020",)},  # the target's own indicator
        {"threshold": 0.0},
        {"threshold": 100.0},
        {"test_size": 0.9},
        {"validation": "kfold"},
        {"imputer_strategy": "zero"},
        {"parameters": {"n_neighbors": 0}},
    ],
)
def test_an_invalid_request_is_rejected(service: ClassificationService, settings: dict) -> None:
    with pytest.raises(InvalidQueryError):
        service.evaluate(_request(**settings))


def test_a_threshold_that_leaves_one_class_is_rejected() -> None:
    rows = synthetic_countries(n=20)
    service = ClassificationService(SyntheticRepository(rows))
    with pytest.raises(InvalidQueryError, match="only one class"):
        service.dataset(_request(threshold=99.0))
