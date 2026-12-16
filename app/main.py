"""Application entry point: ``uvicorn app.main:app``.

Layers:
- data access: ``app.repositories`` (SQLAlchemy queries)
- service: ``app.services`` (business rules)
- presentation: ``app.controllers``
  - server-side rendering: routes + ``app/templates`` (Jinja2)
  - REST API: ``app.controllers.api`` (JSON under ``/api``)
"""

from fastapi import FastAPI

from app.controllers import observation_controller
from app.controllers.api import API_DOCS_URL, period_average_api, reference_data_api


def create_app() -> FastAPI:
    # The OpenAPI schema and its docs page describe only the JSON API;
    # the HTML routes are left out of it (include_in_schema=False).
    app = FastAPI(
        title="Global Health Data Platform",
        openapi_url="/api/openapi.json",
        docs_url=API_DOCS_URL,
        redoc_url=None,
    )
    app.include_router(observation_controller.router)
    app.include_router(reference_data_api.router)
    app.include_router(period_average_api.router)
    return app


app = create_app()
