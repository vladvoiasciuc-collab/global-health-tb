"""Presentation layer (REST): GET /api/indicators/{code}/period-averages.

Most tests replace the service with a fake through app.dependency_overrides,
so they need no database; the full-stack tests at the end use PostgreSQL in
the temporary test schema (conftest.py).
"""

from collections.abc import Iterator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.dependencies import get_period_average_service
from app.domain import IndicatorInfo, PeriodAverageQuery
from app.main import app
from app.services.period_average_service import (
    CountrySeries,
    InvalidQueryError,
    Period,
    PeriodAverageReport,
    UnknownIndicatorError,
)

URL = "/api/indicators/MDG_0000000020/period-averages"

REPORT = PeriodAverageReport(
    indicator=IndicatorInfo("MDG_0000000020", "TB incidence (per 100 000 population)", "per 100 000"),
    periods=(Period(2000, 2004), Period(2005, 2005)),
    series=(CountrySeries("ROU", "Romania", (Decimal("71.01"), None)),),
)


class FakeService:
    """Returns a fixed report, or raises ``error``; records the queries."""

    def __init__(self, error: Exception | None = None) -> None:
        self._error = error
        self.queries: list[PeriodAverageQuery] = []

    def get_report(self, query: PeriodAverageQuery) -> PeriodAverageReport:
        self.queries.append(query)
        if self._error is not None:
            raise self._error
        return REPORT


def _no_database() -> Iterator[None]:
    raise AssertionError("this test used the database")
    yield  # pragma: no cover


@pytest.fixture
def client() -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = _no_database
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _use(service: FakeService) -> FakeService:
    app.dependency_overrides[get_period_average_service] = lambda: service
    return service


def test_report_as_json(client: TestClient) -> None:
    _use(FakeService())

    response = client.get(URL)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {
        "indicator": {
            "code": "MDG_0000000020",
            "name": "TB incidence (per 100 000 population)",
            "unit": "per 100 000",
        },
        "periods": [
            {"start": 2000, "end": 2004, "label": "2000–2004"},
            {"start": 2005, "end": 2005, "label": "2005"},
        ],
        "series": [{"country_iso3": "ROU", "country_name": "Romania", "averages": [71.01, None]}],
    }


def test_averages_are_json_numbers_not_strings(client: TestClient) -> None:
    _use(FakeService())

    body = client.get(URL).text

    assert '"averages":[71.01,null]' in body


def test_query_string_becomes_the_service_query(client: TestClient) -> None:
    service = _use(FakeService())

    client.get(
        URL,
        params={"country": ["ROU", "FRA", "ROU"], "first_year": 2005, "last_year": 2019, "period_years": 3},
    )

    # A repeated country is kept once, in its first position.
    assert service.queries == [PeriodAverageQuery("MDG_0000000020", ("ROU", "FRA"), 2005, 2019, 3)]


def test_defaults_cover_2000_to_2023_in_5_year_periods(client: TestClient) -> None:
    service = _use(FakeService())

    client.get(URL)

    assert service.queries == [PeriodAverageQuery("MDG_0000000020", (), 2000, 2023, 5)]


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (UnknownIndicatorError("unknown indicator 'MDG_0000000020'"), 404),
        (InvalidQueryError("first_year 2010 is after last_year 2009"), 422),
    ],
)
def test_service_errors_become_http_errors(client: TestClient, error: Exception, status_code: int) -> None:
    _use(FakeService(error))

    response = client.get(URL)

    assert response.status_code == status_code
    assert response.json() == {"detail": str(error)}


@pytest.mark.parametrize("params", [{"period_years": "0"}, {"period_years": "-1"}, {"first_year": "abc"}])
def test_malformed_parameters_are_rejected_before_the_service(client: TestClient, params: dict[str, str]) -> None:
    service = _use(FakeService())

    response = client.get(URL, params=params)

    assert response.status_code == 422
    assert service.queries == []


# --- full stack: controller -> service -> repository -> PostgreSQL -------------


def test_full_stack_against_the_database(db_client: TestClient) -> None:
    response = db_client.get(URL, params={"country": ["ROU", "FRA", "KEN"], "first_year": 2010})

    assert response.status_code == 200
    body = response.json()
    assert body["indicator"] == {"code": "MDG_0000000020", "name": "TB incidence", "unit": "per 100 000"}
    assert [p["label"] for p in body["periods"]] == ["2010–2014", "2015–2019", "2020–2023"]
    assert [(s["country_iso3"], s["averages"]) for s in body["series"]] == [
        ("FRA", [None, None, 7.6]),
        ("KEN", [None, None, 259.0]),
        ("ROU", [105.0, None, 65.0]),
    ]


def test_full_stack_unknown_indicator_is_404(db_client: TestClient) -> None:
    response = db_client.get("/api/indicators/NOPE/period-averages", params={"country": "ROU"})

    assert response.status_code == 404
    assert response.json() == {"detail": "unknown indicator 'NOPE'"}


@pytest.mark.parametrize(
    ("params", "detail"),
    [
        ({"first_year": 2010, "last_year": 2009}, "first_year 2010 is after last_year 2009"),
        ({"country": [f"C{n:02}" for n in range(21)]}, "at most 20 countries, got 21"),
    ],
)
def test_full_stack_invalid_queries_are_422(db_client: TestClient, params: dict, detail: str) -> None:
    response = db_client.get(URL, params=params)

    assert response.status_code == 422
    assert response.json() == {"detail": detail}
