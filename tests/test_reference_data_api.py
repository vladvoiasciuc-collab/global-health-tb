"""Presentation layer (REST): the lookup lists under /api.

The first tests replace ObservationService with a fake (no database); the
full-stack tests at the end use PostgreSQL in the temporary test schema
(see conftest.py) and are skipped when it is not reachable.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_observation_service
from app.domain import Option
from app.main import app


class FakeObservationService:
    def __init__(self) -> None:
        self.country_regions: list[str | None] = []

    def list_regions(self) -> list[Option]:
        return [Option("Europe & Central Asia", "Europe & Central Asia"),
                Option("Sub-Saharan Africa", "Sub-Saharan Africa")]

    def list_countries(self, region: str | None = None) -> list[Option]:
        self.country_regions.append(region)
        return [Option("FRA", "France"), Option("ROU", "Romania")]

    def list_indicators(self) -> list[Option]:
        return [Option("MDG_0000000020", "TB incidence")]


@pytest.fixture
def fake_service() -> FakeObservationService:
    return FakeObservationService()


@pytest.fixture
def client(fake_service: FakeObservationService) -> Iterator[TestClient]:
    app.dependency_overrides[get_observation_service] = lambda: fake_service
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_regions_are_plain_names(client: TestClient) -> None:
    response = client.get("/api/regions")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == ["Europe & Central Asia", "Sub-Saharan Africa"]


def test_countries_become_iso3_and_name(client: TestClient, fake_service: FakeObservationService) -> None:
    response = client.get("/api/countries")

    assert response.status_code == 200
    assert response.json() == [{"iso3": "FRA", "name": "France"},
                               {"iso3": "ROU", "name": "Romania"}]
    assert fake_service.country_regions == [None]


def test_region_query_parameter_is_passed_to_the_service(
    client: TestClient, fake_service: FakeObservationService
) -> None:
    # "&" inside the value must arrive encoded, not split the query string.
    client.get("/api/countries", params={"region": "Europe & Central Asia"})

    assert fake_service.country_regions == ["Europe & Central Asia"]


def test_indicators_become_code_and_name(client: TestClient) -> None:
    assert client.get("/api/indicators").json() == [
        {"code": "MDG_0000000020", "name": "TB incidence"}
    ]


def test_docs_are_served_under_api(client: TestClient) -> None:
    assert client.get("/api/docs").status_code == 200
    assert client.get("/redoc").status_code == 404
    assert client.get("/docs").status_code == 404


def test_openapi_describes_only_the_json_api(client: TestClient) -> None:
    paths = client.get("/api/openapi.json").json()["paths"]

    assert all(path.startswith("/api/") for path in paths)
    assert {"/api/regions", "/api/countries", "/api/indicators"} <= set(paths)
    assert "/" not in paths


# --- full stack: controller -> service -> repository -> PostgreSQL -------------


def test_full_stack_regions(db_client: TestClient) -> None:
    assert db_client.get("/api/regions").json() == ["Europe & Central Asia", "Sub-Saharan Africa"]


def test_full_stack_countries_sorted_by_name(db_client: TestClient) -> None:
    assert db_client.get("/api/countries").json() == [
        {"iso3": "FRA", "name": "France"},
        {"iso3": "KEN", "name": "Kenya"},
        {"iso3": "XKX", "name": "Kosovo"},
        {"iso3": "ROU", "name": "Romania"},
    ]


def test_full_stack_countries_of_one_region(db_client: TestClient) -> None:
    response = db_client.get("/api/countries", params={"region": "Europe & Central Asia"})

    assert response.json() == [{"iso3": "FRA", "name": "France"},
                               {"iso3": "ROU", "name": "Romania"}]


def test_full_stack_indicators(db_client: TestClient) -> None:
    assert db_client.get("/api/indicators").json() == [
        {"code": "MDG_0000000020", "name": "TB incidence"},
        {"code": "SH.TBS.CURE.ZS", "name": "Tuberculosis treatment success rate"},
    ]
