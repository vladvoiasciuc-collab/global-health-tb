"""Application entry point: ``uvicorn app.main:app``.

Layers:
- data access: ``app.repositories`` (SQLAlchemy queries)
- service: ``app.services`` (business rules)
- presentation: ``app.controllers``
  - server-side rendering: routes + ``app/templates`` (Jinja2)
  - REST API: ``app.controllers.api`` (JSON under ``/api``)
  - client-side rendering: a page shell + ``app/static/js`` that calls the API
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.controllers import (
    analysis_page_controller,
    classification_page_controller,
    observation_controller,
    period_average_page_controller,
)
from app.controllers.api import (
    API_DOCS_URL,
    analysis_api,
    ml_api,
    period_average_api,
    reference_data_api,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"


def create_app() -> FastAPI:
    # The OpenAPI schema and its docs page describe only the JSON API;
    # the HTML routes are left out of it (include_in_schema=False).
    app = FastAPI(
        title="Global Health Data Platform",
        openapi_url="/api/openapi.json",
        docs_url=API_DOCS_URL,
        redoc_url=None,
    )
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    app.include_router(observation_controller.router)
    app.include_router(period_average_page_controller.router)
    app.include_router(analysis_page_controller.router)
    app.include_router(classification_page_controller.router)
    app.include_router(reference_data_api.router)
    app.include_router(period_average_api.router)
    app.include_router(analysis_api.router)
    app.include_router(ml_api.router)
    return app


app = create_app()
