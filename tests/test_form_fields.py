"""Unit tests for query-string helpers used by the controller layer."""

from app.controllers.form_fields import blank_to_none, to_int_or_none, to_sex_or_none
from app.domain import Sex


def test_blank_to_none_strips_and_treats_empty_as_none():
    assert blank_to_none(None) is None
    assert blank_to_none("") is None
    assert blank_to_none("   ") is None
    assert blank_to_none(" Europe ") == "Europe"
    assert blank_to_none("ROU") == "ROU"


def test_to_int_or_none_parses_years_and_rejects_junk():
    assert to_int_or_none(None) is None
    assert to_int_or_none("") is None
    assert to_int_or_none("  ") is None
    assert to_int_or_none("2019") == 2019
    assert to_int_or_none(" 2020 ") == 2020
    assert to_int_or_none("abc") is None
    assert to_int_or_none("19.5") is None


def test_to_sex_or_none_parses_known_codes():
    assert to_sex_or_none(None) is None
    assert to_sex_or_none("") is None
    assert to_sex_or_none("  ") is None
    assert to_sex_or_none("MLE") is Sex.MLE
    assert to_sex_or_none(" FML ") is Sex.FML
    assert to_sex_or_none("BTSX") is Sex.BTSX
    assert to_sex_or_none("male") is None
    assert to_sex_or_none("UNKNOWN") is None
