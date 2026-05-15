"""Pydantic schemas for the MatchMind public API."""
from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class PredictRequest(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    home_team: str = Field(..., description="Home team name, e.g. 'Arsenal'")
    away_team: str = Field(..., description="Away team name, e.g. 'Chelsea'")


class Probabilities(BaseModel):
    home_win: float
    draw: float
    away_win: float


class TopFeature(BaseModel):
    name: str
    value: float
    importance: float


class PredictResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    home_team: str
    away_team: str
    predicted_outcome: str  # "H", "D", or "A"
    predicted_label: str    # "Home Win", "Draw", "Away Win"
    probabilities: Probabilities
    confidence: float
    top_features: List[TopFeature]
    model_version: str


class TeamsResponse(BaseModel):
    teams: List[str]
    count: int


class HealthResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    status: str
    model_loaded: bool
    model_version: Optional[str] = None
    teams_count: int = 0


class ErrorResponse(BaseModel):
    detail: str


class RecentMatch(BaseModel):
    date: str
    home_team: str
    away_team: str
    predicted: str
    actual: str
    correct: bool
    probabilities: Probabilities
    score: str


class RecentMatchesResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    matches: List[RecentMatch]
    total: int
    correct: int
    accuracy: float
    model_version: Optional[str] = None


class UpcomingFixture(BaseModel):
    date: str
    time: Optional[str] = None
    home_team: str
    away_team: str
    predicted: Optional[str] = None
    predicted_label: Optional[str] = None
    probabilities: Optional[Probabilities] = None
    confidence: Optional[float] = None
    note: Optional[str] = None


class UpcomingFixturesResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    fixtures: List[UpcomingFixture]
    refreshed_at: Optional[str] = None
    model_version: Optional[str] = None
