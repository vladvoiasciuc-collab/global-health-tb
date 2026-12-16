"""Shared fixtures for the tests that need PostgreSQL.

The per-period averages are computed by PostgreSQL, so their repository test
and the full-stack API tests run against a real database, but never against
the application's data: a throwaway schema (test_<random>) is created for the
test session and dropped at the end, and every test runs inside a transaction
that is rolled back. The database comes from TEST_DATABASE_URL or, if that is
not set, from app.database.DATABASE_URL (.env or the default). Without a
reachable database these tests are skipped; all other tests need no database.
"""

import os
from collections.abc import Iterator
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.database import DATABASE_URL, get_db
from app.domain import Sex
from app.main import app
from app.models import Base, Country, Indicator, Observation, Source

CONNECT_TIMEOUT_S = 3
_unreachable_database: list[str] = []

TB_INCIDENCE = "MDG_0000000020"
TB_TREATMENT_SUCCESS = "SH.TBS.CURE.ZS"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    url = os.environ.get("TEST_DATABASE_URL") or DATABASE_URL
    if _unreachable_database:
        pytest.skip(_unreachable_database[0])

    schema = f"test_{uuid4().hex[:12]}"
    admin = create_engine(url, connect_args={"connect_timeout": CONNECT_TIMEOUT_S})
    try:
        with admin.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    except OperationalError as error:
        admin.dispose()
        # Remember the failure so the run does not wait for a timeout per test.
        _unreachable_database.append(f"PostgreSQL is not reachable: {error.orig}")
        pytest.skip(_unreachable_database[0])

    test_engine = create_engine(url, connect_args={"options": f"-csearch_path={schema}"})
    try:
        Base.metadata.create_all(test_engine)
        yield test_engine
    finally:
        test_engine.dispose()
        with admin.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()


@pytest.fixture
def db_session(engine: Engine) -> Iterator[Session]:
    """A session whose work is rolled back after the test."""
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


# (iso3, indicator code, year, sex, value) for the seeded observations.
SEED_OBSERVATIONS = [
    ("ROU", TB_INCIDENCE, 2020, Sex.BTSX, Decimal("65.0")),
    ("ROU", TB_INCIDENCE, 2020, Sex.MLE, Decimal("90.0")),
    ("ROU", TB_INCIDENCE, 2020, Sex.FML, Decimal("40.0")),
    ("ROU", TB_INCIDENCE, 2010, Sex.BTSX, Decimal("105.0")),
    ("ROU", TB_TREATMENT_SUCCESS, 2020, Sex.BTSX, Decimal("84.0")),
    ("FRA", TB_INCIDENCE, 2020, Sex.BTSX, Decimal("7.6")),
    ("FRA", TB_TREATMENT_SUCCESS, 2015, Sex.BTSX, Decimal("70.0")),
    ("KEN", TB_INCIDENCE, 2020, Sex.BTSX, Decimal("259.0")),
    ("KEN", TB_TREATMENT_SUCCESS, 2000, Sex.BTSX, None),
]


@pytest.fixture
def seeded(db_session: Session) -> Session:
    """Four countries (three with a region), two indicators, nine observations."""
    source = Source(name="Test source", url="https://example.org")
    db_session.add(source)
    db_session.add_all(
        [
            Country(iso3="ROU", iso2="RO", name="Romania", region="Europe & Central Asia"),
            Country(iso3="FRA", iso2="FR", name="France", region="Europe & Central Asia"),
            Country(iso3="KEN", iso2="KE", name="Kenya", region="Sub-Saharan Africa"),
            Country(iso3="XKX", iso2="XK", name="Kosovo", region=None),
        ]
    )
    db_session.flush()
    indicators = {
        TB_INCIDENCE: Indicator(code=TB_INCIDENCE, name="TB incidence",
                                unit="per 100 000", source_id=source.source_id),
        TB_TREATMENT_SUCCESS: Indicator(code=TB_TREATMENT_SUCCESS,
                                        name="Tuberculosis treatment success rate",
                                        unit="% of new cases", source_id=source.source_id),
    }
    db_session.add_all(indicators.values())
    db_session.flush()
    db_session.add_all(
        Observation(country_iso3=iso3, indicator_id=indicators[code].indicator_id,
                    year=year, sex=sex.value, value=value)
        for iso3, code, year, sex, value in SEED_OBSERVATIONS
    )
    db_session.flush()
    return db_session


@pytest.fixture
def db_client(seeded: Session) -> Iterator[TestClient]:
    """A test client whose requests use the seeded, rolled-back test session."""

    def test_session() -> Iterator[Session]:
        yield seeded

    app.dependency_overrides[get_db] = test_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
