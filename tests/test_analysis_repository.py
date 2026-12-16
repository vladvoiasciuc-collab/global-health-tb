"""AnalysisRepository against PostgreSQL (a throwaway schema, see conftest.py)."""

from sqlalchemy.orm import Session

from app.domain import CountryMean, IndicatorInfo, YearValue
from app.repositories.analysis_repository import AnalysisRepository
from tests.conftest import TB_INCIDENCE, TB_TREATMENT_SUCCESS


def test_find_indicator(seeded: Session) -> None:
    repository = AnalysisRepository(seeded)
    assert repository.find_indicator(TB_INCIDENCE) == IndicatorInfo(
        TB_INCIDENCE, "TB incidence", "per 100 000"
    )
    assert repository.find_indicator("NOPE") is None


def test_yearly_values_are_both_sexes_ordered_by_name_then_year(seeded: Session) -> None:
    values = AnalysisRepository(seeded).yearly_values(
        TB_INCIDENCE, ("ROU", "FRA", "KEN"), 2000, 2023
    )
    # The male and female values of Romania in 2020 are left out.
    assert values == [
        YearValue("FRA", "France", 2020, 7.6),
        YearValue("KEN", "Kenya", 2020, 259.0),
        YearValue("ROU", "Romania", 2010, 105.0),
        YearValue("ROU", "Romania", 2020, 65.0),
    ]


def test_yearly_values_keep_to_the_years_countries_and_indicator(seeded: Session) -> None:
    repository = AnalysisRepository(seeded)
    assert repository.yearly_values(TB_INCIDENCE, ("ROU",), 2011, 2023) == [
        YearValue("ROU", "Romania", 2020, 65.0)
    ]
    # Kenya's only treatment success value is NULL: no row.
    assert repository.yearly_values(TB_TREATMENT_SUCCESS, ("KEN",), 2000, 2023) == []


def test_country_means_average_both_sexes_over_the_years(seeded: Session) -> None:
    means = AnalysisRepository(seeded).country_means(
        (TB_INCIDENCE, TB_TREATMENT_SUCCESS), 2000, 2023
    )
    # Romania: (105 + 65) / 2 both-sexes values; Kenya's NULL value gives no row.
    assert means == [
        CountryMean("FRA", "France", TB_INCIDENCE, 7.6),
        CountryMean("FRA", "France", TB_TREATMENT_SUCCESS, 70.0),
        CountryMean("KEN", "Kenya", TB_INCIDENCE, 259.0),
        CountryMean("ROU", "Romania", TB_INCIDENCE, 85.0),
        CountryMean("ROU", "Romania", TB_TREATMENT_SUCCESS, 84.0),
    ]


def test_country_means_keep_to_the_years(seeded: Session) -> None:
    means = AnalysisRepository(seeded).country_means((TB_INCIDENCE,), 2000, 2004)
    assert means == []
