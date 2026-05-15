"""FastAPI application entry point for MatchMind."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health, matches, predictions, teams
from app.config import CORS_ORIGINS

app = FastAPI(
    title="MatchMind API",
    description=(
        "Gradient-boosting ensemble (CatBoost + LightGBM + XGBoost) for "
        "English Premier League match outcome prediction."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(teams.router)
app.include_router(predictions.router)
app.include_router(matches.router)


@app.get("/")
def root() -> dict:
    return {
        "name": "MatchMind API",
        "docs": "/docs",
        "health": "/api/health",
    }
