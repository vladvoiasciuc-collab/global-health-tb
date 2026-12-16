"""REST controller: the statistical analyses (lab 5).

``GET /api/analysis/trends?indicator=MDG_0000000020&country=ROU&country=FRA``
fits one OLS line per country and sends the slopes with their 95%
confidence intervals and the Plotly figure, built on the server. Without a
country the lab 4 set (Romania, Moldova, Ukraine, Poland, France) is used.
Errors: 404 for an unknown indicator, 422 for a query that cannot be answered.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.controllers.api import figures
from app.controllers.api.errors import domain_errors_as_http
from app.controllers.api.schemas import TrendsResponse
from app.dependencies import get_analysis_service
from app.domain import TrendQuery
from app.services.analysis_service import (
    DEFAULT_TREND_COUNTRIES,
    TB_INCIDENCE_CODE,
    TREND_FIRST_YEAR,
    TREND_LAST_YEAR,
    AnalysisService,
)

router = APIRouter(prefix="/api/analysis", tags=["analysis"])

Service = Annotated[AnalysisService, Depends(get_analysis_service)]


@router.get("/trends")
def get_trends(
    service: Service,
    indicator: str = TB_INCIDENCE_CODE,
    country: Annotated[
        list[str] | None,
        Query(description="ISO3 code; repeat it for more countries (default: ROU, MDA, UKR, POL, FRA)"),
    ] = None,
    first_year: int = TREND_FIRST_YEAR,
    last_year: int = TREND_LAST_YEAR,
) -> TrendsResponse:
    """One OLS line per country: slope per year, its 95% CI and p-value.
    Countries with fewer than 3 years of data are listed in ``skipped``."""
    # A country repeated in the URL is still one line, in its first position.
    countries = tuple(dict.fromkeys(country)) if country else DEFAULT_TREND_COUNTRIES
    query = TrendQuery(indicator, countries, first_year, last_year)
    with domain_errors_as_http():
        trends = service.trends(query)
    return TrendsResponse.from_domain(trends, figures.trend_lines(trends))
