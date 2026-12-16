"""Unit tests for the domain layer (app.domain)."""

from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from app.domain import (
    FilterOptions,
    ObservationCriteria,
    ObservationListItem,
    Option,
    Sex,
)


def test_sex_values_match_stored_codes():
    assert Sex.MLE.value == "MLE"
    assert Sex.FML.value == "FML"
    assert Sex.BTSX.value == "BTSX"
    assert list(Sex) == [Sex.MLE, Sex.FML, Sex.BTSX]


def test_sex_is_str_enum():
    assert issubclass(Sex, str)
    assert Sex("MLE") is Sex.MLE
    with pytest.raises(ValueError):
        Sex("UNKNOWN")


def test_observation_criteria_defaults_mean_no_filter():
    criteria = ObservationCriteria()
    assert criteria.country_iso3 is None
    assert criteria.indicator_code is None
    assert criteria.region is None
    assert criteria.year_from is None
    assert criteria.year_to is None
    assert criteria.sex is None


def test_observation_criteria_accepts_region_and_sex():
    criteria = ObservationCriteria(region="Europe", sex=Sex.FML, year_from=2010, year_to=2020)
    assert criteria.region == "Europe"
    assert criteria.sex is Sex.FML
    assert criteria.year_from == 2010
    assert criteria.year_to == 2020


def test_observation_criteria_is_frozen():
    criteria = ObservationCriteria(region="Africa")
    with pytest.raises(FrozenInstanceError):
        criteria.region = "Europe"


def test_observation_list_item_holds_display_fields():
    item = ObservationListItem(
        country_name="Romania",
        country_iso3="ROU",
        region="Europe",
        indicator_code="MDG_0000000020",
        indicator_name="Tuberculosis incidence (per 100,000 population)",
        unit="per 100,000",
        year=2019,
        sex="BTSX",
        value=Decimal("66.0000"),
    )
    assert item.country_iso3 == "ROU"
    assert item.region == "Europe"
    assert item.value == Decimal("66.0000")


def test_filter_options_groups_dropdown_choices():
    options = FilterOptions(
        countries=[Option(value="ROU", label="Romania")],
        indicators=[Option(value="MDG_0000000020", label="TB incidence")],
        regions=[Option(value="Europe", label="Europe")],
        sexes=[Option(value="MLE", label="Male")],
    )
    assert options.countries[0].label == "Romania"
    assert options.regions[0].value == "Europe"
    assert options.sexes[0].value == "MLE"
