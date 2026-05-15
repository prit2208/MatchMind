"""GET /api/teams - list known teams."""
from fastapi import APIRouter, HTTPException

from app.ml.predict import Predictor
from app.schemas import TeamsResponse

router = APIRouter(prefix="/api", tags=["teams"])


@router.get("/teams", response_model=TeamsResponse)
def list_teams() -> TeamsResponse:
    predictor = Predictor.get()
    if not predictor.teams:
        raise HTTPException(status_code=503, detail="Teams list unavailable - model not loaded.")
    return TeamsResponse(teams=predictor.teams, count=len(predictor.teams))
