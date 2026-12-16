"""Controller tests with FastAPI TestClient and a fake service (no Postgres)."""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_observation_service
from app.domain import (
    FilterOptions,
    ObservationCriteria,
    ObservationListItem,
    Option,
    Sex,
)
from app.main import app
from app.services.observation_service import ObservationPage, ObservationService


SAMPLE_ITEM = ObservationListItem(
    country_name="Romania",
    country_iso3="ROU",
    region="Europe",
    indicator_code="MDG_0000000020",
    indicator_name="TB incidence",
    unit="per 100,000",
    year=2019,
    sex="BTSX",
    value=Decimal("66.0000"),
)


class FakeObservationService:
    def __init__(self) -> None:
        self.calls: list[tuple[ObservationCriteria, int]] = []

    def get_page(self, criteria: ObservationCriteria, number: int) -> ObservationPage:
        self.calls.append((criteria, number))
        return ObservationPage(
            items=[SAMPLE_ITEM],
            number=number,
            size=20,
            total_items=45 if number == 1 else 45,
        )

    def get_filter_options(self) -> FilterOptions:
        return FilterOptions(
            countries=[Option(value="ROU", label="Romania"), Option(value="NGA", label="Nigeria")],
            indicators=[Option(value="MDG_0000000020", label="TB incidence")],
            regions=[Option(value="Africa", label="Africa"), Option(value="Europe", label="Europe")],
            sexes=[
                Option(value="MLE", label="Male"),
                Option(value="FML", label="Female"),
                Option(value="BTSX", label="Both sexes"),
            ],
        )


@pytest.fixture
def fake_service() -> FakeObservationService:
    return FakeObservationService()


@pytest.fixture
def client(fake_service: FakeObservationService):
    app.dependency_overrides[get_observation_service] = lambda: fake_service
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_observations_page_renders_table_and_filters(client: TestClient, fake_service: FakeObservationService):
    response = client.get("/")
    assert response.status_code == 200
    html = response.text
    assert "TB Observations" in html
    assert "Romania (ROU)" in html
    assert "TB incidence" in html
    assert "2019" in html
    assert "66.0000" in html or "66" in html
    assert 'name="country"' in html
    assert 'name="indicator"' in html
    assert 'name="region"' in html
    assert 'name="sex"' in html
    assert 'name="year_from"' in html
    assert 'name="year_to"' in html
    assert "Apply filters" in html
    assert "45 rows" in html
    assert "page 1 of 3" in html
    assert fake_service.calls[0][0] == ObservationCriteria()
    assert fake_service.calls[0][1] == 1


def test_query_params_are_parsed_into_criteria_including_region(
    client: TestClient, fake_service: FakeObservationService
):
    response = client.get(
        "/",
        params={
            "country": "ROU",
            "indicator": "MDG_0000000020",
            "region": "Europe",
            "sex": "FML",
            "year_from": "2010",
            "year_to": "2020",
            "page": 2,
        },
    )
    assert response.status_code == 200
    criteria, page_number = fake_service.calls[0]
    assert criteria == ObservationCriteria(
        country_iso3="ROU",
        indicator_code="MDG_0000000020",
        region="Europe",
        year_from=2010,
        year_to=2020,
        sex=Sex.FML,
    )
    assert page_number == 2
    assert 'name="region"' in response.text
    assert 'value="Europe" selected' in response.text
    assert 'value="ROU" selected' in response.text
    assert 'value="FML" selected' in response.text


def test_blank_and_invalid_filters_become_none(client: TestClient, fake_service: FakeObservationService):
    response = client.get(
        "/",
        params={
            "country": "  ",
            "region": "",
            "sex": "unknown",
            "year_from": "not-a-year",
        },
    )
    assert response.status_code == 200
    criteria, _page_number = fake_service.calls[0]
    assert criteria == ObservationCriteria()


def test_pagination_links_keep_existing_filters(client: TestClient):
    response = client.get("/", params={"region": "Europe", "page": 1})
    assert response.status_code == 200
    # 45 total items, page size 20 -> 3 pages, so a Next link must be present.
    assert "Next" in response.text
    assert "page=2" in response.text
    assert "region=Europe" in response.text
    # Page 1 has no previous page.
    assert "Previous" not in response.text


def test_page_below_one_is_rejected(client: TestClient):
    response = client.get("/", params={"page": 0})
    assert response.status_code == 422


def test_controller_does_not_touch_the_real_service_class(fake_service: FakeObservationService):
    # The override must replace the composition-root factory, not ObservationService itself.
    assert not isinstance(fake_service, ObservationService)
    app.dependency_overrides[get_observation_service] = lambda: fake_service
    try:
        with TestClient(app) as test_client:
            assert test_client.get("/").status_code == 200
    finally:
        app.dependency_overrides.clear()
