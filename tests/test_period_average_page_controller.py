"""Presentation layer (client-side rendering): the page shell and its scripts.

The page itself needs no database: the client fixture fails any test that
touches one.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app

SCRIPTS = [
    "api-client.js",
    "period-averages-model.js",
    "period-averages-view.js",
    "period-averages-page.js",
]


def _no_database() -> Iterator[None]:
    raise AssertionError("the page shell used the database")
    yield  # pragma: no cover


@pytest.fixture
def client() -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = _no_database
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_page_shell_loads_the_client_side_code(client: TestClient) -> None:
    response = client.get("/period-averages")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    assert '<script type="module" src="http://testserver/static/js/period-averages-page.js">' in html
    assert "https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js" in html
    assert 'href="/api/docs"' in html
    # Filled in by the browser, not by the server.
    assert '<select id="indicator"></select>' in html
    assert '<select id="region"></select>' in html
    assert '<select id="period-years"></select>' in html
    assert '<ul id="country-list"></ul>' in html
    assert '<table id="averages-table" class="striped"></table>' in html
    assert "Countries (at most 8)" in html


@pytest.mark.parametrize("script", SCRIPTS)
def test_scripts_are_served_as_javascript(client: TestClient, script: str) -> None:
    response = client.get(f"/static/js/{script}")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]


def test_only_the_api_client_calls_fetch(client: TestClient) -> None:
    for script in SCRIPTS:
        source = client.get(f"/static/js/{script}").text
        assert ("fetch(" in source) == (script == "api-client.js"), script


def test_scripts_never_use_inner_html(client: TestClient) -> None:
    for script in SCRIPTS:
        assert ".innerHTML" not in client.get(f"/static/js/{script}").text, script


def test_navigation_links_both_pages_and_marks_the_current_one(client: TestClient) -> None:
    html = client.get("/period-averages").text

    assert '<a href="/">Observations</a>' in html
    assert '<a href="/period-averages" class="active">Averages per period</a>' in html


def test_page_shell_is_not_in_the_api_schema(client: TestClient) -> None:
    paths = client.get("/api/openapi.json").json()["paths"]

    assert "/period-averages" not in paths
