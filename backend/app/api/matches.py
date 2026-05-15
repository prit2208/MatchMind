"""GET /api/matches/recent and /api/matches/upcoming."""
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.config import RECENT_PREDICTIONS_PATH, UPCOMING_FIXTURES_PATH
from app.ml.predict import Predictor
from app.schemas import (
    RecentMatch,
    RecentMatchesResponse,
    UpcomingFixture,
    UpcomingFixturesResponse,
)

router = APIRouter(prefix="/api/matches", tags=["matches"])


@router.get("/recent", response_model=RecentMatchesResponse)
def recent_matches(limit: int = 30) -> RecentMatchesResponse:
    """Held-out matches the model didn't see in training, with predictions."""
    if not Path(RECENT_PREDICTIONS_PATH).exists():
        raise HTTPException(
            status_code=503,
            detail="Recent predictions not available. Retrain the model.",
        )
    data = json.loads(Path(RECENT_PREDICTIONS_PATH).read_text())
    limited = data[: max(limit, 1)]
    correct = sum(1 for r in limited if r["correct"])
    total = len(limited)
    accuracy = correct / total if total > 0 else 0.0
    predictor = Predictor.get()
    return RecentMatchesResponse(
        matches=[RecentMatch(**r) for r in limited],
        total=total,
        correct=correct,
        accuracy=accuracy,
        model_version=predictor.metadata.get("version"),
    )


@router.get("/upcoming", response_model=UpcomingFixturesResponse)
def upcoming_fixtures() -> UpcomingFixturesResponse:
    """Future EPL fixtures with model predictions (cached on disk)."""
    if not Path(UPCOMING_FIXTURES_PATH).exists():
        # Return an empty list rather than 404 - the frontend handles it
        return UpcomingFixturesResponse(fixtures=[], refreshed_at=None, model_version=None)
    data = json.loads(Path(UPCOMING_FIXTURES_PATH).read_text())
    return UpcomingFixturesResponse(
        fixtures=[UpcomingFixture(**f) for f in data.get("fixtures", [])],
        refreshed_at=data.get("refreshed_at"),
        model_version=data.get("model_version"),
    )
