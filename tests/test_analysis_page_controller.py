"""The analysis page shell (lab 5) and its scripts. The page needs no
database: the client fixture fails any test that touches one."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.controllers.analysis_page_controller import PLOTLY_JS
from app.database import get_db
from app.main import app

SCRIPTS = ["analysis-model.js", "analysis-view.js", "analysis-page.js"]


def _no_database() -> Iterator[None]:
    raise AssertionError("the page shell used the database")
    yield  # pragma: no cover


@pytest.fixture
def client() -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = _no_database
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_page_shell_has_the_trend_form_and_empty_result(client: TestClient) -> None:
    response = client.get("/analysis")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    assert '<script type="module" src="http://testserver/static/js/analysis-page.js">' in html
    assert f'<script src="{PLOTLY_JS}"' in html
    assert 'href="/api/docs"' in html
    # Filled in by the browser, not by the server.
    assert '<select id="trend-indicator"></select>' in html
    assert '<ul id="trend-country-list"></ul>' in html
    assert '<table id="trend-table"></table>' in html
    assert 'id="trend-first-year" type="number" min="2000" max="2024" step="1" value="2000"' in html
    assert 'id="trend-last-year" type="number" min="2000" max="2024" step="1" value="2023"' in html
    assert "Fit up to 2019" in html
    assert "Countries (at most 8)" in html


def test_the_numbers_are_explained_under_the_result(client: TestClient) -> None:
    html = client.get("/analysis").text
    for term in ["Slope per year", "95% confidence interval", "p-value", "R²", "Reading"]:
        assert f"<dt>{term}</dt>" in html


@pytest.mark.parametrize("script", [*SCRIPTS, "api-client.js"])
def test_scripts_are_served_as_javascript(client: TestClient, script: str) -> None:
    response = client.get(f"/static/js/{script}")
    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]


def test_the_api_client_asks_for_the_trends(client: TestClient) -> None:
    assert '"/analysis/trends"' in client.get("/static/js/api-client.js").text


def test_page_scripts_never_fetch_or_write_html(client: TestClient) -> None:
    for script in SCRIPTS:
        source = client.get(f"/static/js/{script}").text
        assert "fetch(" not in source, script
        assert ".innerHTML" not in source, script


def test_navigation_marks_the_analysis_page(client: TestClient) -> None:
    html = client.get("/analysis").text
    assert '<a href="/">Observations</a>' in html
    assert '<a href="/period-averages">Averages per period</a>' in html
    assert '<a href="/analysis" class="active">Analysis</a>' in html


def test_page_shell_is_not_in_the_api_schema(client: TestClient) -> None:
    paths = client.get("/api/openapi.json").json()["paths"]
    assert "/analysis" not in paths
    assert "/api/analysis/trends" in paths
