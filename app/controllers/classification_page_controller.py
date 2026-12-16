"""Controller for the classification page (lab 5), rendered in the browser.

It serves the page shell with the task's fixed facts (periods, features,
defaults); the algorithms and their parameters come from the REST API, and
the browser builds the inputs from them. No service and no database here.
"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.controllers.analysis_page_controller import PLOTLY_JS
from app.controllers.api import API_DOCS_URL
from app.controllers.templating import templates
from app.services.classification_service import (
    DEFAULT_RANDOM_STATE,
    DEFAULT_TEST_SIZE,
    DEFAULT_THRESHOLD,
    END_PERIOD,
    FEATURES,
    MAX_TEST_SIZE,
    MAX_THRESHOLD,
    MIN_TEST_SIZE,
    MIN_THRESHOLD,
    START_PERIOD,
)

router = APIRouter(include_in_schema=False)


def _period(years: tuple[int, int]) -> str:
    return f"{years[0]}–{years[1]}"


@router.get("/classification", response_class=HTMLResponse)
def show_classification(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "classification.html",
        {
            "start_period": _period(START_PERIOD),
            "end_period": _period(END_PERIOD),
            "features": FEATURES,
            "threshold": DEFAULT_THRESHOLD,
            "min_threshold": MIN_THRESHOLD,
            "max_threshold": MAX_THRESHOLD,
            "test_size": DEFAULT_TEST_SIZE,
            "min_test_size": MIN_TEST_SIZE,
            "max_test_size": MAX_TEST_SIZE,
            "random_state": DEFAULT_RANDOM_STATE,
            "api_docs_url": API_DOCS_URL,
            "plotly_js": PLOTLY_JS,
        },
    )
