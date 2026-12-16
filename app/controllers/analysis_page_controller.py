"""Controller for the analysis page (lab 5), rendered in the browser.

It only serves the page shell; the browser asks the REST API for the
analyses and draws the Plotly figures they contain, so this route needs no
service and no database.
"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.controllers.api import API_DOCS_URL
from app.controllers.templating import templates
from app.services.analysis_service import (
    MAX_TREND_COUNTRIES,
    PRE_PANDEMIC_LAST_YEAR,
    TREND_FIRST_YEAR,
    TREND_LAST_YEAR,
)

router = APIRouter(include_in_schema=False)

# plotly.js from its CDN, the version that plotly.py (requirements.txt) writes
# its figures for.
PLOTLY_JS = "https://cdn.plot.ly/plotly-4.1.1.min.js"
# The years the database covers.
MIN_YEAR = 2000
MAX_YEAR = 2024


@router.get("/analysis", response_class=HTMLResponse)
def show_analysis(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "analysis.html",
        {
            "first_year": TREND_FIRST_YEAR,
            "last_year": TREND_LAST_YEAR,
            "pre_pandemic_last_year": PRE_PANDEMIC_LAST_YEAR,
            "min_year": MIN_YEAR,
            "max_year": MAX_YEAR,
            "max_countries": MAX_TREND_COUNTRIES,
            "api_docs_url": API_DOCS_URL,
            "plotly_js": PLOTLY_JS,
        },
    )
