"""About 180 synthetic countries for the classification tests (no database).

As in the real data, TB incidence fell most where treatment worked well and
HIV was rare, and least where HIV was common; spending and treatment success
rise with wealth, plus noise. About half the countries fall by at least 30%;
a model can learn which ones, but not perfectly.
"""

import random

from app.domain import CountryMean
from app.services.classification_service import (
    END_PERIOD,
    START_PERIOD,
    TB_INCIDENCE_CODE,
)

N_COUNTRIES = 180
# Every 20th country has no HIV value (for the imputer); every 30th has no
# TB incidence at the end (no target, dropped).
NO_HIV_EVERY = 20
NO_END_EVERY = 30
TREATMENT, HIV, SPENDING, GDP = (
    "SH.TBS.CURE.ZS",
    "SH.DYN.AIDS.ZS",
    "SH.XPD.CHEX.GD.ZS",
    "NY.GDP.PCAP.CD",
)


def synthetic_countries(
    n: int = N_COUNTRIES, seed: int = 1
) -> dict[tuple[int, int], list[CountryMean]]:
    """The country means of each period: the features and TB incidence at the
    start, TB incidence at the end."""
    rng = random.Random(seed)
    start_rows: list[CountryMean] = []
    end_rows: list[CountryMean] = []
    for i in range(n):
        log_gdp = rng.uniform(2.6, 5.0)
        treatment = min(98.0, max(30.0, 62 + 8 * (log_gdp - 2.6) + rng.gauss(0, 9)))
        hiv = 10 ** rng.gauss(0.2 - 0.5 * (log_gdp - 2.6), 0.5)
        spending = max(1.0, 3 + 1.5 * (log_gdp - 2.6) + rng.gauss(0, 1.5))
        start_tb = 10 ** rng.uniform(0.8, 2.8)
        change = -0.30 - 0.012 * (treatment - 75) + 0.02 * hiv + rng.gauss(0, 0.08)
        start = {
            TREATMENT: treatment,
            HIV: hiv,
            SPENDING: spending,
            GDP: 10**log_gdp,
            TB_INCIDENCE_CODE: start_tb,
        }
        if i % NO_HIV_EVERY == 0:
            del start[HIV]
        iso3, name = f"C{i:03}", f"Country {i}"
        start_rows += [CountryMean(iso3, name, code, value) for code, value in start.items()]
        if i % NO_END_EVERY != NO_END_EVERY - 1:
            end_rows.append(CountryMean(iso3, name, TB_INCIDENCE_CODE, start_tb * (1 + change)))
    return {START_PERIOD: start_rows, END_PERIOD: end_rows}


class SyntheticRepository:
    """Stands in for AnalysisRepository.country_means(): the rows of the
    requested period, and a record of what was asked."""

    def __init__(self, rows_by_period=None) -> None:
        self._rows_by_period = synthetic_countries() if rows_by_period is None else rows_by_period
        self.calls: list[tuple[tuple[str, ...], int, int]] = []

    def country_means(self, indicator_codes, first_year, last_year, sex=None):
        self.calls.append((tuple(indicator_codes), first_year, last_year))
        rows = self._rows_by_period[(first_year, last_year)]
        return [row for row in rows if row.indicator_code in indicator_codes]
