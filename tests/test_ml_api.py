"""REST API of the classification: JSON shape and status codes, on the
synthetic countries (no database)."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_classification_service
from app.main import app
from app.services.classification_service import FEATURES, ClassificationService
from tests.synthetic_countries import SyntheticRepository

EVALUATIONS = "/api/ml/classification/evaluations"


@pytest.fixture
def client() -> Iterator[TestClient]:
    app.dependency_overrides[get_classification_service] = lambda: ClassificationService(
        SyntheticRepository()
    )
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_algorithms_describe_their_parameters(client: TestClient) -> None:
    response = client.get("/api/ml/algorithms")

    assert response.status_code == 200
    algorithms = response.json()
    assert [a["key"] for a in algorithms] == ["dummy", "knn", "svm"]
    k = algorithms[1]["parameters"][0]
    assert k == {
        "name": "n_neighbors",
        "label": "k (neighbours)",
        "kind": "int",
        "default": 5,
        "minimum": 1.0,
        "maximum": 50.0,
        "choices": [],
        "help": "small k follows noise, large k smooths too much",
    }
    kernel = algorithms[2]["parameters"][1]
    assert (kernel["kind"], kernel["choices"]) == ("choice", ["linear", "rbf"])


def test_an_evaluation_with_the_defaults(client: TestClient) -> None:
    response = client.post(EVALUATIONS, json={"algorithm": "knn"})

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "algorithm", "parameters", "validation", "n_countries", "n_positive",
        "n_evaluated", "metrics", "predictions", "duration_ms",
    }
    assert body["validation"] == "holdout"
    assert body["parameters"] == {"n_neighbors": 5, "weights": "uniform", "metric": "euclidean"}
    assert set(body["metrics"]) == {
        "tp", "tn", "fp", "fn", "sensitivity", "specificity", "precision", "npv", "accuracy",
    }
    metrics = body["metrics"]
    assert metrics["tp"] + metrics["tn"] + metrics["fp"] + metrics["fn"] == body["n_evaluated"]
    assert len(body["predictions"]) == body["n_evaluated"]
    assert set(body["predictions"][0]) == {"country_iso3", "country_name", "actual", "predicted"}


def test_leave_one_out_with_the_svm(client: TestClient) -> None:
    body = client.post(
        EVALUATIONS,
        json={"algorithm": "svm", "parameters": {"C": 10, "kernel": "rbf"}, "validation": "loo"},
    ).json()
    assert body["n_evaluated"] == body["n_countries"]
    assert body["parameters"]["C"] == 10.0


def test_the_baseline_may_have_an_undefined_ratio(client: TestClient) -> None:
    body = client.post(EVALUATIONS, json={"algorithm": "dummy", "validation": "loo"}).json()
    # It predicts one class only, so either precision or NPV divides by zero.
    assert None in (body["metrics"]["precision"], body["metrics"]["npv"])


def test_an_unknown_algorithm_is_404(client: TestClient) -> None:
    response = client.post(EVALUATIONS, json={"algorithm": "forest"})
    assert response.status_code == 404
    assert "forest" in response.json()["detail"]


@pytest.mark.parametrize(
    "body",
    [
        {"algorithm": "knn", "parameters": {"n_neighbors": 0}},  # service: out of range
        {"algorithm": "knn", "parameters": {"C": 1}},  # service: not a KNN parameter
        {"algorithm": "knn", "feature_codes": ["MDG_0000000020"]},  # service: not a feature
        {"algorithm": "knn", "feature_codes": []},  # service: no feature
        {"algorithm": "knn", "threshold": 0},  # Pydantic: below the minimum
        {"algorithm": "knn", "test_size": 0.9},  # Pydantic: above the maximum
        {"algorithm": "knn", "validation": "kfold"},  # Pydantic: not a choice
        {"parameters": {}},  # Pydantic: no algorithm
    ],
)
def test_invalid_settings_are_422(client: TestClient, body: dict) -> None:
    assert client.post(EVALUATIONS, json=body).status_code == 422


def test_the_features_default_to_all_of_the_task(client: TestClient) -> None:
    schema = client.get("/api/openapi.json").json()
    body_schema = schema["components"]["schemas"]["ClassificationRequestBody"]
    assert body_schema["properties"]["feature_codes"]["type"] == "array"
    assert list(FEATURES) == [
        "SH.TBS.CURE.ZS", "SH.DYN.AIDS.ZS", "SH.XPD.CHEX.GD.ZS", "NY.GDP.PCAP.CD",
    ]
