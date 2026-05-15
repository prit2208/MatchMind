"""Smoke tests for the public API. Requires a trained model on disk."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import MODEL_PATH
from app.main import app

client = TestClient(app)

needs_model = pytest.mark.skipif(
    not Path(MODEL_PATH).exists(),
    reason="Trained model not found - run `python -m app.ml.train` first.",
)


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["name"] == "MatchMind API"


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "model_loaded" in body


@needs_model
def test_teams():
    r = client.get("/api/teams")
    assert r.status_code == 200
    body = r.json()
    assert body["count"] > 0
    assert isinstance(body["teams"], list)


@needs_model
def test_predict_known_teams():
    teams = client.get("/api/teams").json()["teams"]
    home, away = teams[0], teams[1]
    r = client.post("/api/predict", json={"home_team": home, "away_team": away})
    assert r.status_code == 200
    body = r.json()
    assert body["predicted_outcome"] in ("H", "D", "A")
    p = body["probabilities"]
    s = p["home_win"] + p["draw"] + p["away_win"]
    assert abs(s - 1.0) < 1e-3
    assert len(body["top_features"]) == 5


@needs_model
def test_predict_unknown_team():
    r = client.post("/api/predict", json={"home_team": "Mars FC", "away_team": "Arsenal"})
    assert r.status_code == 400


@needs_model
def test_predict_same_team():
    teams = client.get("/api/teams").json()["teams"]
    r = client.post("/api/predict", json={"home_team": teams[0], "away_team": teams[0]})
    assert r.status_code == 400
