"""Tests of AnalysisService.trends() with a fake repository: no database,
and data whose answer is known in advance."""

import pytest

from app.domain import IndicatorInfo, TrendQuery, YearValue
from app.errors import InvalidQueryError, UnknownIndicatorError
from app.services.analysis_service import (
    MAX_TREND_COUNTRIES,
    TB_INCIDENCE_CODE,
    AnalysisService,
)

TB = IndicatorInfo(TB_INCIDENCE_CODE, "Tuberculosis incidence", "per 100 000")


class FakeRepository:
    """Holds yearly values in memory and answers like AnalysisRepository."""

    def __init__(self, values: list[YearValue]) -> None:
        self.values = values
        self.calls: list[tuple] = []

    def find_indicator(self, code: str) -> IndicatorInfo | None:
        return TB if code == TB.code else None

    def yearly_values(self, indicator_code, country_iso3s, first_year, last_year, sex=None):
        self.calls.append((indicator_code, country_iso3s, first_year, last_year))
        return sorted(
            (
                v
                for v in self.values
                if v.country_iso3 in country_iso3s and first_year <= v.year <= last_year
            ),
            key=lambda v: (v.country_name, v.year),
        )


def line(iso3: str, name: str, intercept_2000: float, slope: float, years) -> list[YearValue]:
    """Values exactly on a straight line."""
    return [YearValue(iso3, name, y, intercept_2000 + slope * (y - 2000)) for y in years]


def noisy_line(iso3: str, name: str, start: float, slope: float, years) -> list[YearValue]:
    """A straight line plus a small symmetric wiggle (+0.5, -0.5, ...), so the
    slope stays the same and the interval is narrow but not zero."""
    return [
        YearValue(iso3, name, y, start + slope * (y - 2000) + (0.5 if i % 2 else -0.5))
        for i, y in enumerate(years)
    ]


def query(*iso3s: str, first_year: int = 2000, last_year: int = 2023) -> TrendQuery:
    return TrendQuery(TB_INCIDENCE_CODE, iso3s, first_year, last_year)


def test_a_perfect_line_gives_its_slope_and_intercept() -> None:
    service = AnalysisService(FakeRepository(line("ROU", "Romania", 150, -5, range(2000, 2011))))

    trends = service.trends(query("ROU"))

    (trend,) = trends.trends
    assert trend.slope.value == pytest.approx(-5)
    # value = intercept + slope * year, so the intercept is the value at year 0.
    assert trend.intercept == pytest.approx(150 + 5 * 2000)
    assert trend.r_squared == pytest.approx(1)
    assert (trend.n, trend.first_year, trend.last_year) == (11, 2000, 2010)
    assert trends.skipped == ()


def test_a_clear_decline_has_an_interval_below_zero() -> None:
    values = noisy_line("FRA", "France", 15, -0.4, range(2000, 2024))
    trend = AnalysisService(FakeRepository(values)).trends(query("FRA")).trends[0]

    assert trend.slope.value == pytest.approx(-0.4, abs=0.01)
    assert trend.slope.ci_low < trend.slope.value < trend.slope.ci_high < 0
    assert trend.slope.p_value < 0.001


def test_no_trend_has_an_interval_around_zero() -> None:
    # Up, down, up, down: no direction.
    values = [YearValue("POL", "Poland", y, 20 + (3 if y % 2 else -3)) for y in range(2000, 2012)]
    trend = AnalysisService(FakeRepository(values)).trends(query("POL")).trends[0]

    assert trend.slope.ci_low < 0 < trend.slope.ci_high
    assert trend.slope.p_value > 0.05


def test_a_constant_series_has_a_zero_slope_and_no_nan() -> None:
    # Nigeria's WHO series is 219 in every year 2000-2023.
    values = [YearValue("NGA", "Nigeria", y, 219.0) for y in range(2000, 2024)]
    trend = AnalysisService(FakeRepository(values)).trends(query("NGA")).trends[0]

    assert (trend.slope.value, trend.slope.ci_low, trend.slope.ci_high) == (0.0, 0.0, 0.0)
    assert trend.slope.p_value == 1.0
    assert trend.r_squared == 0.0
    assert trend.intercept == 219.0


def test_the_last_year_limits_the_fit() -> None:
    # Falls by 5 a year until 2019, then jumps up: stopping at 2019 gives -5.
    values = line("UKR", "Ukraine", 120, -5, range(2000, 2020)) + [
        YearValue("UKR", "Ukraine", y, 200) for y in range(2020, 2024)
    ]
    service = AnalysisService(FakeRepository(values))

    to_2019 = service.trends(query("UKR", last_year=2019)).trends[0]
    to_2023 = service.trends(query("UKR", last_year=2023)).trends[0]

    assert to_2019.slope.value == pytest.approx(-5)
    assert to_2023.slope.value > to_2019.slope.value
    assert (to_2019.last_year, to_2023.last_year) == (2019, 2023)


def test_countries_with_fewer_than_three_years_are_skipped() -> None:
    values = line("ROU", "Romania", 150, -5, range(2000, 2010)) + line(
        "MDA", "Moldova", 100, -2, [2000, 2001]
    )
    trends = AnalysisService(FakeRepository(values)).trends(query("ROU", "MDA", "XXX"))

    assert [t.country_iso3 for t in trends.trends] == ["ROU"]
    assert trends.skipped == ("MDA", "XXX")


def test_trends_are_in_the_repository_order_and_keep_their_points() -> None:
    values = line("ROU", "Romania", 150, -5, range(2000, 2005)) + line(
        "FRA", "France", 15, -0.5, range(2000, 2005)
    )
    trends = AnalysisService(FakeRepository(values)).trends(query("ROU", "FRA"))

    assert [t.country_name for t in trends.trends] == ["France", "Romania"]
    assert [p.year for p in trends.trends[1].points] == [2000, 2001, 2002, 2003, 2004]
    assert trends.indicator == TB


def test_the_query_reaches_the_repository() -> None:
    repository = FakeRepository([])
    AnalysisService(repository).trends(query("ROU", first_year=2005, last_year=2019))
    assert repository.calls == [(TB_INCIDENCE_CODE, ("ROU",), 2005, 2019)]


def test_an_unknown_indicator_is_reported() -> None:
    service = AnalysisService(FakeRepository([]))
    with pytest.raises(UnknownIndicatorError):
        service.trends(TrendQuery("NOPE", ("ROU",), 2000, 2023))


@pytest.mark.parametrize(
    "bad_query",
    [
        query("ROU", first_year=2020, last_year=2010),  # reversed years
        query("ROU", first_year=2010, last_year=2011),  # fewer than 3 years
        query(),  # no country
        query(*[f"C{i:02d}" for i in range(MAX_TREND_COUNTRIES + 1)]),  # too many
    ],
)
def test_an_invalid_query_is_rejected(bad_query: TrendQuery) -> None:
    with pytest.raises(InvalidQueryError):
        AnalysisService(FakeRepository([])).trends(bad_query)
