"""REST API of the trend analysis: JSON shape and status codes.

Most tests replace the service's repository with the in-memory fake of
test_analysis_service.py; the last one goes through PostgreSQL."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_analysis_service
from app.main import app
from app.services.analysis_service import TB_INCIDENCE_CODE, AnalysisService
from tests.test_analysis_service import FakeRepository, line

URL = "/api/analysis/trends"


@pytest.fixture
def client() -> Iterator[TestClient]:
    values = (
        line("ROU", "Romania", 150, -5, range(2000, 2024))
        + line("FRA", "France", 15, -0.5, range(2000, 2024))
        + line("MDA", "Moldova", 100, -2, [2000, 2001])
    )
    app.dependency_overrides[get_analysis_service] = lambda: AnalysisService(
        FakeRepository(values)
    )
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_trends_answer_with_slopes_intervals_and_a_figure(client: TestClient) -> None:
    response = client.get(URL, params={"country": ["ROU", "FRA", "MDA"]})

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"indicator", "first_year", "last_year", "trends", "skipped", "figure"}
    assert body["indicator"]["code"] == TB_INCIDENCE_CODE
    assert (body["first_year"], body["last_year"]) == (2000, 2023)
    assert [t["country_iso3"] for t in body["trends"]] == ["FRA", "ROU"]
    assert body["skipped"] == ["MDA"]

    romania = body["trends"][1]
    assert set(romania) == {
        "country_iso3", "country_name", "n", "first_year", "last_year",
        "slope", "intercept", "r_squared",
    }
    assert set(romania["slope"]) == {"value", "ci_low", "ci_high", "p_value"}
    assert romania["slope"]["value"] == pytest.approx(-5)
    assert romania["n"] == 24


def test_the_figure_has_points_and_a_line_per_country(client: TestClient) -> None:
    figure = client.get(URL, params={"country": ["ROU", "FRA"]}).json()["figure"]

    assert set(figure) >= {"data", "layout"}
    modes = [trace["mode"] for trace in figure["data"]]
    assert modes == ["markers", "lines", "markers", "lines"]
    # The fitted line of Romania (second country) runs from 2000 to 2023.
    assert figure["data"][3]["x"] == [2000, 2023]
    assert figure["layout"]["xaxis"]["title"]["text"] == "Year"


def test_the_axis_title_names_the_unit_once() -> None:
    from app.controllers.api.figures import axis_title
    from app.domain import IndicatorInfo

    tb = IndicatorInfo("MDG_0000000020", "TB incidence (per 100 000 population)", "per 100 000")
    success = IndicatorInfo("SH.TBS.CURE.ZS", "Tuberculosis treatment success rate", "% of new cases")
    assert axis_title(tb) == "TB incidence (per 100 000 population)"
    assert axis_title(success) == "Tuberculosis treatment success rate (% of new cases)"


def test_without_countries_the_lab4_set_is_used(client: TestClient) -> None:
    body = client.get(URL).json()
    # Of the default set, the fake data have Romania, France and Moldova (2 years).
    assert [t["country_iso3"] for t in body["trends"]] == ["FRA", "ROU"]
    assert body["skipped"] == ["MDA", "UKR", "POL"]


def test_the_last_year_is_passed_on(client: TestClient) -> None:
    body = client.get(URL, params={"country": "ROU", "last_year": 2019}).json()
    assert body["last_year"] == 2019
    assert body["trends"][0]["last_year"] == 2019
    assert body["trends"][0]["n"] == 20


def test_an_unknown_indicator_is_404(client: TestClient) -> None:
    response = client.get(URL, params={"indicator": "NOPE", "country": "ROU"})
    assert response.status_code == 404
    assert "NOPE" in response.json()["detail"]


@pytest.mark.parametrize(
    "params",
    [
        {"country": "ROU", "first_year": 2020, "last_year": 2010},  # reversed
        {"country": "ROU", "first_year": 2010, "last_year": 2011},  # too short
        {"country": [f"C{i:02d}" for i in range(9)]},  # too many countries
        {"country": "ROU", "first_year": "soon"},  # not a number (FastAPI)
    ],
)
def test_an_invalid_query_is_422(client: TestClient, params: dict) -> None:
    assert client.get(URL, params=params).status_code == 422


def test_trends_through_postgresql(db_client: TestClient) -> None:
    # Seeded: Romania has 2 both-sexes years only, so it is skipped.
    response = db_client.get(URL, params={"country": ["ROU", "KEN"]})
    assert response.status_code == 200
    assert response.json()["trends"] == []
    assert response.json()["skipped"] == ["ROU", "KEN"]
