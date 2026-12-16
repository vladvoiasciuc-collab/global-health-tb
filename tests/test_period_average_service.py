"""Service layer: periods, validation, rounding and the per-country series,
with an in-memory fake repository (no database)."""

from decimal import Decimal

import pytest

from app.domain import IndicatorInfo, PeriodAverage, PeriodAverageQuery, Sex
from app.services.period_average_service import (
    MAX_COUNTRIES,
    CountrySeries,
    InvalidQueryError,
    Period,
    PeriodAverageService,
    UnknownIndicatorError,
)

TB_INCIDENCE = IndicatorInfo("MDG_0000000020", "TB incidence (per 100 000 population)", "per 100 000")


class FakeRepository:
    def __init__(self, averages: list[PeriodAverage]) -> None:
        self._averages = averages
        self.calls: list[tuple[PeriodAverageQuery, Sex]] = []

    def find_indicator(self, code: str) -> IndicatorInfo | None:
        return TB_INCIDENCE if code == TB_INCIDENCE.code else None

    def average_by_period(self, query: PeriodAverageQuery, *, sex: Sex) -> list[PeriodAverage]:
        self.calls.append((query, sex))
        return self._averages


def _query(**overrides) -> PeriodAverageQuery:
    values = {
        "indicator_code": TB_INCIDENCE.code,
        "country_iso3s": ("FRA", "ROU"),
        "first_year": 2000,
        "last_year": 2023,
        "period_years": 5,
    } | overrides
    return PeriodAverageQuery(**values)


def test_report_has_one_series_per_country_aligned_with_the_periods() -> None:
    repository = FakeRepository(
        [
            PeriodAverage("FRA", "France", 2000, Decimal("10.4875"), 5),
            PeriodAverage("ROU", "Romania", 2005, Decimal("120.6"), 5),
            PeriodAverage("ROU", "Romania", 2020, Decimal("66.505"), 4),
        ]
    )
    query = _query()

    report = PeriodAverageService(repository).get_report(query)

    # Only the both-sexes values are averaged.
    assert repository.calls == [(query, Sex.BTSX)]
    assert report.indicator == TB_INCIDENCE
    assert report.periods == (
        Period(2000, 2004),
        Period(2005, 2009),
        Period(2010, 2014),
        Period(2015, 2019),
        Period(2020, 2023),
    )
    # Rounded to 2 decimals; None where a country has no data.
    assert report.series == (
        CountrySeries("FRA", "France", (Decimal("10.49"), None, None, None, None)),
        CountrySeries("ROU", "Romania", (None, Decimal("120.60"), None, None, Decimal("66.51"))),
    )


@pytest.mark.parametrize(
    ("average", "rounded"),
    [
        (Decimal("2.345"), Decimal("2.35")),  # half up, not half even (2.34)
        (Decimal("2.355"), Decimal("2.36")),
        (Decimal("2.3449"), Decimal("2.34")),
        (Decimal("7"), Decimal("7.00")),
    ],
)
def test_averages_are_rounded_half_up_to_two_decimals(average: Decimal, rounded: Decimal) -> None:
    repository = FakeRepository([PeriodAverage("ROU", "Romania", 2000, average, 1)])

    report = PeriodAverageService(repository).get_report(_query(last_year=2004))

    assert report.series[0].averages == (rounded,)
    assert str(report.series[0].averages[0]) == str(rounded)


@pytest.mark.parametrize(
    ("first_year", "last_year", "period_years", "expected"),
    [
        (2000, 2009, 5, [(2000, 2004), (2005, 2009)]),
        (2000, 2001, 5, [(2000, 2001)]),
        (2020, 2020, 1, [(2020, 2020)]),
        (2000, 2006, 3, [(2000, 2002), (2003, 2005), (2006, 2006)]),
    ],
)
def test_periods_cover_the_years_and_the_last_one_may_be_shorter(
    first_year: int, last_year: int, period_years: int, expected: list[tuple[int, int]]
) -> None:
    query = _query(first_year=first_year, last_year=last_year, period_years=period_years)

    report = PeriodAverageService(FakeRepository([])).get_report(query)

    assert [(p.start, p.end) for p in report.periods] == expected
    assert report.series == ()


@pytest.mark.parametrize(
    ("period", "label"),
    [(Period(2000, 2004), "2000–2004"), (Period(2020, 2020), "2020")],
)
def test_period_label(period: Period, label: str) -> None:
    assert period.label == label


def test_unknown_indicator() -> None:
    service = PeriodAverageService(FakeRepository([]))

    with pytest.raises(UnknownIndicatorError, match="'NOPE'"):
        service.get_report(_query(indicator_code="NOPE"))


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"period_years": 0}, "period_years must be at least 1"),
        ({"first_year": 2010, "last_year": 2009}, "first_year 2010 is after last_year 2009"),
        (
            {"country_iso3s": tuple(f"C{n:02}" for n in range(MAX_COUNTRIES + 1))},
            f"at most {MAX_COUNTRIES} countries",
        ),
    ],
)
def test_invalid_queries_never_reach_the_repository(overrides: dict, message: str) -> None:
    repository = FakeRepository([])

    with pytest.raises(InvalidQueryError, match=message):
        PeriodAverageService(repository).get_report(_query(**overrides))
    assert repository.calls == []


def test_exactly_the_maximum_number_of_countries_is_allowed() -> None:
    countries = tuple(f"C{n:02}" for n in range(MAX_COUNTRIES))

    PeriodAverageService(FakeRepository([])).get_report(_query(country_iso3s=countries))
