"""The classification page shell (lab 5) and its scripts. The page needs no
database: the client fixture fails any test that touches one."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.controllers.analysis_page_controller import PLOTLY_JS
from app.database import get_db
from app.main import app
from app.services.classification_service import FEATURES

SCRIPTS = ["classification-model.js", "classification-view.js", "classification-page.js"]


def _no_database() -> Iterator[None]:
    raise AssertionError("the page shell used the database")
    yield  # pragma: no cover


@pytest.fixture
def client() -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = _no_database
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_page_shell_states_the_task_and_loads_its_scripts(client: TestClient) -> None:
    response = client.get("/classification")

    assert response.status_code == 200
    html = response.text
    assert '<script type="module" src="http://testserver/static/js/classification-page.js">' in html
    assert f'<script src="{PLOTLY_JS}"' in html
    assert "from what a country looked like in 2000–2004" in html
    assert "fell by at least 30% by 2015–2019" in html
    assert "start TB incidence is not a feature" in html


def test_the_inputs_of_the_algorithms_are_left_to_the_browser(client: TestClient) -> None:
    html = client.get("/classification").text
    # Built from GET /api/ml/algorithms, not by the server.
    assert '<select id="algorithm"></select>' in html
    assert '<div id="parameters" class="filters"></div>' in html


def test_the_settings_have_their_defaults(client: TestClient) -> None:
    html = client.get("/classification").text
    assert '<option value="holdout" selected>' in html
    assert '<option value="loo">' in html
    assert 'id="test-size" type="number" min="0.1" max="0.5" step="0.05" value="0.2"' in html
    assert 'id="threshold" type="number" min="1" max="99" step="1" value="30"' in html
    assert 'id="random-state" type="number" step="1" value="42"' in html
    for code in FEATURES:
        assert f'<input type="checkbox" value="{code}" checked>' in html


def test_the_metrics_are_explained(client: TestClient) -> None:
    html = client.get("/classification").text
    for term in ["TP, FN, FP, TN", "Hold-out or leave-one-out", "The baseline"]:
        assert f"<dt>{term}</dt>" in html


@pytest.mark.parametrize("script", [*SCRIPTS, "api-client.js"])
def test_scripts_are_served_as_javascript(client: TestClient, script: str) -> None:
    response = client.get(f"/static/js/{script}")
    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]


def test_the_api_client_posts_the_evaluations(client: TestClient) -> None:
    source = client.get("/static/js/api-client.js").text
    assert '"/ml/algorithms"' in source
    assert '"/ml/classification/evaluations"' in source
    assert 'method: "POST"' in source


def test_page_scripts_never_fetch_or_write_html(client: TestClient) -> None:
    for script in SCRIPTS:
        source = client.get(f"/static/js/{script}").text
        assert "fetch(" not in source, script
        assert ".innerHTML" not in source, script


def test_navigation_marks_the_classification_page(client: TestClient) -> None:
    html = client.get("/classification").text
    assert '<a href="/analysis">Analysis</a>' in html
    assert '<a href="/classification" class="active">Classification</a>' in html


def test_page_shell_is_not_in_the_api_schema(client: TestClient) -> None:
    paths = client.get("/api/openapi.json").json()["paths"]
    assert "/classification" not in paths
    assert "/api/ml/classification/evaluations" in paths
