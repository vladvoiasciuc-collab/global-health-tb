"""Repository tests against an in-memory SQLite database (no live Postgres)."""

from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.domain import ObservationCriteria, Sex
from app.models import Base, Country, Indicator, Observation, Source
from app.repositories.observation_repository import ObservationRepository


@pytest.fixture
def session() -> Session:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionFactory = sessionmaker(bind=engine, autoflush=False)
    db = SessionFactory()

    source = Source(source_id=1, name="WHO", url="https://example.org")
    db.add(source)
    db.add_all(
        [
            Country(iso3="ROU", iso2="RO", name="Romania", region="Europe"),
            Country(iso3="NGA", iso2="NG", name="Nigeria", region="Africa"),
            Country(iso3="ATA", iso2="AQ", name="Antarctica", region=None),
        ]
    )
    db.add_all(
        [
            Indicator(
                indicator_id=1,
                code="MDG_0000000020",
                name="TB incidence",
                unit="per 100,000",
                source_id=1,
            ),
            Indicator(
                indicator_id=2,
                code="SH.TBS.CURE.ZS",
                name="TB treatment success",
                unit="%",
                source_id=1,
            ),
        ]
    )
    db.add_all(
        [
            Observation(
                observation_id=1,
                country_iso3="ROU",
                indicator_id=1,
                year=2019,
                sex="BTSX",
                value=Decimal("66.0000"),
                is_outlier=False,
            ),
            Observation(
                observation_id=2,
                country_iso3="ROU",
                indicator_id=1,
                year=2020,
                sex="MLE",
                value=Decimal("70.0000"),
                is_outlier=False,
            ),
            Observation(
                observation_id=3,
                country_iso3="NGA",
                indicator_id=1,
                year=2019,
                sex="BTSX",
                value=Decimal("219.0000"),
                is_outlier=True,
            ),
            Observation(
                observation_id=4,
                country_iso3="NGA",
                indicator_id=2,
                year=2018,
                sex="FML",
                value=Decimal("86.0000"),
                is_outlier=False,
            ),
            Observation(
                observation_id=5,
                country_iso3="ATA",
                indicator_id=1,
                year=2015,
                sex="BTSX",
                value=None,
                is_outlier=False,
            ),
        ]
    )
    db.commit()
    try:
        yield db
    finally:
        db.close()
        engine.dispose()


@pytest.fixture
def repository(session: Session) -> ObservationRepository:
    return ObservationRepository(session)


def test_find_without_criteria_returns_all_in_stable_order(repository: ObservationRepository):
    items = repository.find(ObservationCriteria(), limit=20, offset=0)
    assert [(item.country_name, item.year, item.indicator_code, item.sex) for item in items] == [
        ("Antarctica", 2015, "MDG_0000000020", "BTSX"),
        ("Nigeria", 2019, "MDG_0000000020", "BTSX"),
        ("Nigeria", 2018, "SH.TBS.CURE.ZS", "FML"),
        ("Romania", 2020, "MDG_0000000020", "MLE"),
        ("Romania", 2019, "MDG_0000000020", "BTSX"),
    ]
    assert repository.count(ObservationCriteria()) == 5


def test_find_filters_by_region_through_country_join(repository: ObservationRepository):
    items = repository.find(ObservationCriteria(region="Europe"), limit=20, offset=0)
    assert {item.country_iso3 for item in items} == {"ROU"}
    assert all(item.region == "Europe" for item in items)
    assert repository.count(ObservationCriteria(region="Europe")) == 2
    assert repository.count(ObservationCriteria(region="Africa")) == 2
    assert repository.count(ObservationCriteria(region="Asia")) == 0


def test_find_filters_by_country_indicator_years_and_sex(repository: ObservationRepository):
    items = repository.find(
        ObservationCriteria(
            country_iso3="ROU",
            indicator_code="MDG_0000000020",
            year_from=2019,
            year_to=2019,
            sex=Sex.BTSX,
        ),
        limit=20,
        offset=0,
    )
    assert len(items) == 1
    assert items[0].country_iso3 == "ROU"
    assert items[0].year == 2019
    assert items[0].sex == "BTSX"
    assert items[0].value == Decimal("66.0000")
    assert items[0].indicator_name == "TB incidence"
    assert items[0].unit == "per 100,000"


def test_find_respects_limit_and_offset(repository: ObservationRepository):
    first = repository.find(ObservationCriteria(), limit=2, offset=0)
    second = repository.find(ObservationCriteria(), limit=2, offset=2)
    assert len(first) == 2
    assert len(second) == 2
    assert first[0].country_name != second[0].country_name or first[0].year != second[0].year or first[0].indicator_code != second[0].indicator_code
    # The two pages must not overlap and must follow the same stable order.
    all_items = repository.find(ObservationCriteria(), limit=20, offset=0)
    assert first == all_items[0:2]
    assert second == all_items[2:4]


def test_list_filter_options_are_sorted_and_skip_null_regions(repository: ObservationRepository):
    countries = repository.list_countries()
    assert [option.value for option in countries] == ["ATA", "NGA", "ROU"]
    assert countries[2].label == "Romania"

    indicators = repository.list_indicators()
    assert [option.label for option in indicators] == ["TB incidence", "TB treatment success"]

    regions = repository.list_regions()
    assert [option.value for option in regions] == ["Africa", "Europe"]
    assert all(option.value == option.label for option in regions)
