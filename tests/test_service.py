"""Unit tests for the service layer, using a fake repository (no database)."""

from decimal import Decimal

import pytest

from app.domain import (
    FilterOptions,
    ObservationCriteria,
    ObservationListItem,
    Option,
    Sex,
)
from app.services.observation_service import ObservationPage, ObservationService


def _item(country: str, year: int, n: int) -> ObservationListItem:
    return ObservationListItem(
        country_name=country,
        country_iso3=country[:3].upper(),
        region="Europe",
        indicator_code="MDG_0000000020",
        indicator_name="TB incidence",
        unit="per 100,000",
        year=year,
        sex="BTSX",
        value=Decimal(n),
    )


class FakeObservationRepository:
    def __init__(self, items: list[ObservationListItem]) -> None:
        self.items = items
        self.find_calls: list[tuple[ObservationCriteria, int, int]] = []
        self.count_calls: list[ObservationCriteria] = []

    def find(self, criteria: ObservationCriteria, *, limit: int, offset: int) -> list[ObservationListItem]:
        self.find_calls.append((criteria, limit, offset))
        return self.items[offset:offset + limit]

    def count(self, criteria: ObservationCriteria) -> int:
        self.count_calls.append(criteria)
        return len(self.items)

    def list_countries(self) -> list[Option]:
        return [Option(value="ROU", label="Romania")]

    def list_indicators(self) -> list[Option]:
        return [Option(value="MDG_0000000020", label="TB incidence")]

    def list_regions(self) -> list[Option]:
        return [Option(value="Europe", label="Europe")]


def test_page_size_must_be_at_least_one():
    with pytest.raises(ValueError, match="page_size must be at least 1"):
        ObservationService(FakeObservationRepository([]), page_size=0)


def test_get_page_rejects_page_numbers_below_one():
    service = ObservationService(FakeObservationRepository([]), page_size=20)
    with pytest.raises(ValueError, match="page numbers start at 1"):
        service.get_page(ObservationCriteria(), 0)


def test_get_page_computes_offset_and_pagination_flags():
    items = [_item("Romania", 2000 + i, i) for i in range(45)]
    repo = FakeObservationRepository(items)
    service = ObservationService(repo, page_size=20)
    criteria = ObservationCriteria(region="Europe")

    page1 = service.get_page(criteria, 1)
    assert page1.number == 1
    assert page1.size == 20
    assert page1.total_items == 45
    assert page1.total_pages == 3
    assert page1.has_previous is False
    assert page1.has_next is True
    assert len(page1.items) == 20
    assert repo.find_calls[-1] == (criteria, 20, 0)
    assert repo.count_calls[-1] is criteria

    page2 = service.get_page(criteria, 2)
    assert page2.has_previous is True
    assert page2.has_next is True
    assert repo.find_calls[-1] == (criteria, 20, 20)

    page3 = service.get_page(criteria, 3)
    assert len(page3.items) == 5
    assert page3.has_previous is True
    assert page3.has_next is False
    assert page3.total_pages == 3
    assert repo.find_calls[-1] == (criteria, 20, 40)


def test_empty_result_still_has_one_page():
    service = ObservationService(FakeObservationRepository([]), page_size=20)
    page = service.get_page(ObservationCriteria(), 1)
    assert page.total_items == 0
    assert page.total_pages == 1
    assert page.items == []
    assert page.has_next is False
    assert page.has_previous is False


def test_observation_page_total_pages_never_zero():
    page = ObservationPage(items=[], number=1, size=20, total_items=0)
    assert page.total_pages == 1


def test_get_filter_options_includes_fixed_sex_labels():
    service = ObservationService(FakeObservationRepository([]))
    options = service.get_filter_options()
    assert isinstance(options, FilterOptions)
    assert options.countries == [Option(value="ROU", label="Romania")]
    assert options.indicators == [Option(value="MDG_0000000020", label="TB incidence")]
    assert options.regions == [Option(value="Europe", label="Europe")]
    assert options.sexes == [
        Option(value="MLE", label="Male"),
        Option(value="FML", label="Female"),
        Option(value="BTSX", label="Both sexes"),
    ]
