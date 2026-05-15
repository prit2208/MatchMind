"""Predictor service.

A singleton that lazy-loads the trained ensemble + FeatureBuilder state and
exposes `.predict(home, away)` for the API layer. Thread-safe enough for
FastAPI's default sync handlers.
"""
from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd

from app.config import METADATA_PATH, MODEL_PATH, TEAMS_PATH
from app.ml.ensemble import Ensemble
from app.ml.features import FEATURE_NAMES, FeatureBuilder

OUTCOME_LABELS = {"H": "Home Win", "D": "Draw", "A": "Away Win"}


class Predictor:
    _instance: "Optional[Predictor]" = None
    _lock = threading.Lock()

    def __init__(self) -> None:
        self.model: Optional[Ensemble] = None
        self.builder: Optional[FeatureBuilder] = None
        self.teams: List[str] = []
        self.metadata: Dict = {}
        self._feature_importances: Dict[str, float] = {}

    # ------------------------------------------------------------------
    @classmethod
    def get(cls) -> "Predictor":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
                    cls._instance._load()
        return cls._instance

    # ------------------------------------------------------------------
    def _load(self) -> None:
        if not Path(MODEL_PATH).exists():
            return  # leave self.model = None; health endpoint reports it
        bundle = joblib.load(MODEL_PATH)
        self.model = bundle["model"]
        self.builder = FeatureBuilder.from_state_dict(bundle["feature_builder_state"])
        if Path(TEAMS_PATH).exists():
            self.teams = json.loads(Path(TEAMS_PATH).read_text())
        if Path(METADATA_PATH).exists():
            self.metadata = json.loads(Path(METADATA_PATH).read_text())
        self._feature_importances = self.model.feature_importances(FEATURE_NAMES)

    # ------------------------------------------------------------------
    def is_ready(self) -> bool:
        return self.model is not None and self.builder is not None

    # ------------------------------------------------------------------
    def known_team(self, name: str) -> bool:
        return name in self.teams

    # ------------------------------------------------------------------
    def predict(self, home: str, away: str) -> Dict:
        if not self.is_ready():
            raise RuntimeError(
                "Model is not loaded. Run `python -m app.ml.train` first."
            )
        if home == away:
            raise ValueError("Home and away teams must differ.")
        if not self.known_team(home):
            raise ValueError(f"Unknown home team: {home}")
        if not self.known_team(away):
            raise ValueError(f"Unknown away team: {away}")

        x = self.builder.transform_pair(home, away, pd.Timestamp.today().normalize())
        label, probs = self.model.predict_one(x)

        top = self._top_features(x)
        return {
            "home_team": home,
            "away_team": away,
            "predicted_outcome": label,
            "predicted_label": OUTCOME_LABELS[label],
            "probabilities": {
                "home_win": probs.get("H", 0.0),
                "draw": probs.get("D", 0.0),
                "away_win": probs.get("A", 0.0),
            },
            "confidence": float(max(probs.values())),
            "top_features": top,
            "model_version": self.metadata.get("version", "unknown"),
        }

    # ------------------------------------------------------------------
    def _top_features(self, x: np.ndarray, k: int = 5) -> List[Dict]:
        items: List[Tuple[str, float, float]] = []
        for name, val in zip(FEATURE_NAMES, x):
            imp = self._feature_importances.get(name, 0.0)
            items.append((name, float(val), float(imp)))
        items.sort(key=lambda t: t[2], reverse=True)
        return [
            {"name": name, "value": round(val, 3), "importance": round(imp, 4)}
            for name, val, imp in items[:k]
        ]
