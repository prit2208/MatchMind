"""Fetch upcoming Premier League fixtures and run them through the model."""
from __future__ import annotations

import io
from datetime import date
from typing import List, Optional

import httpx
import pandas as pd

FIXTURES_URL = "https://www.football-data.co.uk/fixtures.csv"
PREMIER_LEAGUE_DIV = "E0"

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
}


def fetch_fixtures_csv(timeout: int = 30) -> pd.DataFrame:
    """Download the master fixtures CSV from football-data.co.uk."""
    with httpx.Client(timeout=timeout, follow_redirects=True,
                      headers=DEFAULT_HEADERS) as client:
        r = client.get(FIXTURES_URL)
        r.raise_for_status()
    # Strip UTF-8 BOM if present; football-data.co.uk sometimes prefixes one
    content = r.content
    if content.startswith(b"\xef\xbb\xbf"):
        content = content[3:]
    df = pd.read_csv(io.BytesIO(content), encoding="latin-1")
    df.columns = df.columns.str.strip()
    return df


def filter_upcoming_epl(df: pd.DataFrame, today: Optional[date] = None) -> pd.DataFrame:
    if today is None:
        today = date.today()
    if "Div" not in df.columns:
        raise ValueError(f"Unexpected fixtures.csv schema - columns: {list(df.columns)[:10]}")
    df = df[df["Div"] == PREMIER_LEAGUE_DIV].copy()
    df["Date"] = pd.to_datetime(df["Date"], format="mixed", dayfirst=True, errors="coerce")
    df = df.dropna(subset=["Date", "HomeTeam", "AwayTeam"])
    df = df[df["Date"].dt.date >= today]
    df["HomeTeam"] = df["HomeTeam"].astype(str).str.strip()
    df["AwayTeam"] = df["AwayTeam"].astype(str).str.strip()
    keep = ["Date", "HomeTeam", "AwayTeam"]
    if "Time" in df.columns:
        keep.append("Time")
    return df[keep].sort_values("Date").reset_index(drop=True)


def predict_upcoming(predictor, fixtures: pd.DataFrame) -> List[dict]:
    out: List[dict] = []
    for _, m in fixtures.iterrows():
        home, away = m["HomeTeam"], m["AwayTeam"]
        if not predictor.known_team(home) or not predictor.known_team(away):
            out.append({
                "date": m["Date"].date().isoformat(),
                "time": m.get("Time", ""),
                "home_team": home,
                "away_team": away,
                "predicted": None,
                "predicted_label": None,
                "probabilities": None,
                "confidence": None,
                "note": "team not in training set",
            })
            continue
        result = predictor.predict(home, away)
        out.append({
            "date": m["Date"].date().isoformat(),
            "time": m.get("Time", ""),
            "home_team": home,
            "away_team": away,
            "predicted": result["predicted_outcome"],
            "predicted_label": result["predicted_label"],
            "probabilities": result["probabilities"],
            "confidence": result["confidence"],
            "note": None,
        })
    return out
