"""Machine learning: the parameter descriptions, their checks and the pipeline."""

import pytest
from sklearn.dummy import DummyClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from app.errors import InvalidQueryError
from app.ml.algorithms import ALGORITHMS, ParameterSpec, build_pipeline

DUMMY = ALGORITHMS["dummy"]
KNN = ALGORITHMS["knn"]
SVM = ALGORITHMS["svm"]


def test_the_baseline_comes_first_then_knn_and_svm() -> None:
    assert list(ALGORITHMS) == ["dummy", "knn", "svm"]
    assert DUMMY.parse({}) == {"strategy": "most_frequent"}


def test_every_parameter_is_described_for_the_page() -> None:
    for algorithm in ALGORITHMS.values():
        for spec in algorithm.parameters:
            assert spec.label and spec.help, (algorithm.key, spec.name)
            if spec.kind == "choice":
                assert spec.default in spec.choices
            else:
                assert spec.minimum <= spec.default <= spec.maximum


def test_defaults_are_filled_in() -> None:
    assert KNN.parse({}) == {"n_neighbors": 5, "weights": "uniform", "metric": "euclidean"}
    assert KNN.parse({"n_neighbors": 9})["n_neighbors"] == 9
    assert SVM.parse({"kernel": "linear"}) == {"C": 1.0, "kernel": "linear", "gamma": 0.1}


def test_a_whole_float_is_accepted_as_an_int() -> None:
    value = KNN.parse({"n_neighbors": 3.0})["n_neighbors"]
    assert value == 3
    assert isinstance(value, int)


def test_float_parameters_become_floats() -> None:
    assert isinstance(SVM.parse({"C": 10})["C"], float)


@pytest.mark.parametrize(
    ("algorithm", "values", "message"),
    [
        (KNN, {"n_neighbors": 0}, "n_neighbors must be between 1 and 50"),
        (KNN, {"n_neighbors": 51}, "n_neighbors must be between 1 and 50"),
        (KNN, {"n_neighbors": 2.5}, "n_neighbors must be a whole number"),
        (KNN, {"n_neighbors": "five"}, "n_neighbors must be a number"),
        (KNN, {"n_neighbors": True}, "n_neighbors must be a number"),
        (KNN, {"weights": "closest"}, "weights must be one of: uniform, distance"),
        (KNN, {"C": 1}, "has no parameter 'C'"),
        (SVM, {"C": 0}, "C must be between 0.001 and 1000"),
        (SVM, {"kernel": "poly"}, "kernel must be one of: linear, rbf"),
        (DUMMY, {"strategy": "constant"}, "strategy must be one of"),
    ],
)
def test_invalid_parameters_are_rejected(algorithm, values: dict, message: str) -> None:
    with pytest.raises(InvalidQueryError, match=message):
        algorithm.parse(values)


def test_a_parameter_with_only_a_minimum() -> None:
    spec = ParameterSpec(name="trees", label="Trees", kind="int", default=10, minimum=1)
    assert spec.parse(5000) == 5000
    with pytest.raises(InvalidQueryError, match="trees must be at least 1"):
        spec.parse(0)


def test_every_algorithm_builds_with_its_defaults() -> None:
    expected = {"dummy": DummyClassifier, "knn": KNeighborsClassifier, "svm": SVC}
    for key, algorithm in ALGORITHMS.items():
        pipeline = build_pipeline(algorithm, algorithm.parse({}), imputer_strategy="median", scale=True)
        assert isinstance(pipeline.named_steps["model"], expected[key])


def test_the_pipeline_imputes_then_scales_then_classifies() -> None:
    pipeline = build_pipeline(KNN, KNN.parse({"n_neighbors": 3}), imputer_strategy="mean", scale=True)

    assert list(pipeline.named_steps) == ["imputer", "scaler", "model"]
    assert pipeline.named_steps["imputer"].strategy == "mean"
    assert isinstance(pipeline.named_steps["scaler"], StandardScaler)
    assert pipeline.named_steps["model"].n_neighbors == 3


def test_the_scaler_can_be_left_out() -> None:
    pipeline = build_pipeline(KNN, KNN.parse({}), imputer_strategy="median", scale=False)
    assert list(pipeline.named_steps) == ["imputer", "model"]
