"""GET /api/health - liveness + model readiness."""
from fastapi import APIRouter

from app.ml.predict import Predictor
from app.schemas import HealthResponse

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    p = Predictor.get()
    return HealthResponse(
        status="ok",
        model_loaded=p.is_ready(),
        model_version=p.metadata.get("version"),
        teams_count=len(p.teams),
    )
