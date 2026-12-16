"""REST controller: the classification algorithms and their evaluation (lab 5).

``GET /api/ml/algorithms`` lists the algorithms with the description of
their parameters, so the page builds its inputs from them.
``POST /api/ml/classification/evaluations`` runs one evaluation. It is a
POST because its settings are a JSON document, not a few query parameters;
nothing is stored on the server. Errors: 404 for an unknown algorithm, 422
for settings that cannot be used.

The routes are plain ``def``: FastAPI runs them in a thread pool, so a
leave-one-out evaluation does not block the other requests.
"""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.controllers.api.errors import domain_errors_as_http
from app.controllers.api.schemas import (
    AlgorithmResponse,
    ClassificationRequestBody,
    ClassificationResultResponse,
)
from app.dependencies import get_classification_service
from app.services.classification_service import ClassificationService

router = APIRouter(prefix="/api/ml", tags=["machine learning"])

Service = Annotated[ClassificationService, Depends(get_classification_service)]


@router.get("/algorithms")
def list_algorithms(service: Service) -> list[AlgorithmResponse]:
    return [AlgorithmResponse.from_domain(algorithm) for algorithm in service.algorithms()]


@router.post("/classification/evaluations")
def evaluate(body: ClassificationRequestBody, service: Service) -> ClassificationResultResponse:
    """One evaluation: the confusion matrix, its metrics and the prediction
    for each evaluated country."""
    with domain_errors_as_http():
        result = service.evaluate(body.to_domain())
    return ClassificationResultResponse.from_domain(result)
