"""POST /api/predict - return ensemble prediction for a fixture."""
from fastapi import APIRouter, HTTPException

from app.ml.predict import Predictor
from app.schemas import PredictRequest, PredictResponse

router = APIRouter(prefix="/api", tags=["predictions"])


@router.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest) -> PredictResponse:
    predictor = Predictor.get()
    if not predictor.is_ready():
        raise HTTPException(
            status_code=503,
            detail="Model not loaded. Train it first: `python -m app.ml.train`.",
        )
    try:
        result = predictor.predict(req.home_team, req.away_team)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return PredictResponse(**result)
