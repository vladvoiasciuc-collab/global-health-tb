"""Data access layer for the analyses (lab 5): the values the statistics
are computed from. Only both-sexes values are read, and joining ``country``
keeps out the regional and world aggregates, which are not in that table."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain import CountryMean, IndicatorInfo, Sex, YearValue
from app.models import Country, Indicator, Observation


class AnalysisRepository:
    """Only data access. No statistics, no HTTP."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def find_indicator(self, code: str) -> IndicatorInfo | None:
        query = select(Indicator.code, Indicator.name, Indicator.unit).where(
            Indicator.code == code
        )
        row = self._session.execute(query).one_or_none()
        return IndicatorInfo(**row._mapping) if row is not None else None

    def yearly_values(
        self,
        indicator_code: str,
        country_iso3s: tuple[str, ...],
        first_year: int,
        last_year: int,
        sex: Sex = Sex.BTSX,
    ) -> list[YearValue]:
        """The yearly values of one indicator for some countries, ordered by
        country name, then year. Years without a value are left out."""
        statement = (
            select(Country.iso3, Country.name, Observation.year, Observation.value)
            .join(Observation, Observation.country_iso3 == Country.iso3)
            .join(Indicator, Observation.indicator_id == Indicator.indicator_id)
            .where(
                Indicator.code == indicator_code,
                Country.iso3.in_(country_iso3s),
                Observation.year.between(first_year, last_year),
                Observation.sex == sex.value,
                Observation.value.is_not(None),
            )
            .order_by(Country.name, Observation.year)
        )
        return [
            YearValue(
                country_iso3=row.iso3,
                country_name=row.name,
                year=row.year,
                value=float(row.value),
            )
            for row in self._session.execute(statement)
        ]

    def country_means(
        self,
        indicator_codes: tuple[str, ...],
        first_year: int,
        last_year: int,
        sex: Sex = Sex.BTSX,
    ) -> list[CountryMean]:
        """The mean of each indicator per country over the years, computed in
        PostgreSQL; a country without any value of an indicator in those years
        has no row for it. Ordered by country name, then indicator code."""
        statement = (
            select(
                Country.iso3,
                Country.name,
                Indicator.code,
                func.avg(Observation.value).label("value"),
            )
            .join(Observation, Observation.country_iso3 == Country.iso3)
            .join(Indicator, Observation.indicator_id == Indicator.indicator_id)
            .where(
                Indicator.code.in_(indicator_codes),
                Observation.year.between(first_year, last_year),
                Observation.sex == sex.value,
                Observation.value.is_not(None),
            )
            .group_by(Country.iso3, Country.name, Indicator.code)
            .order_by(Country.name, Indicator.code)
        )
        return [
            CountryMean(
                country_iso3=row.iso3,
                country_name=row.name,
                indicator_code=row.code,
                value=float(row.value),
            )
            for row in self._session.execute(statement)
        ]
