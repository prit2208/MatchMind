"""Feature engineering for EPL match outcome prediction.

We compute, for every match in the input DataFrame, a feature vector that
ONLY uses information available BEFORE kickoff (no data leakage):

    - home_elo, away_elo, elo_diff       (rolling Elo rating system)
    - home_form, away_form, form_diff    (points-per-match over FORM_WINDOW)
    - home_gd_form, away_gd_form         (rolling goal difference)
    - home_h2h, away_h2h                 (head-to-head win share)
    - home_rest_days, away_rest_days     (days since last match)
    - is_home (constant 1, included for ensemble compatibility)

The state-building loop walks matches in chronological order; the feature
row for match N is built from the state AFTER match N-1, and only then is
the state updated using the FTR of match N.
"""
from __future__ import annotations

from collections import defaultdict, deque
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from app.config import ELO_DEFAULT, ELO_HOME_ADVANTAGE, ELO_K, FORM_WINDOW

FEATURE_NAMES: List[str] = [
    "home_elo",
    "away_elo",
    "elo_diff",
    "home_form",
    "away_form",
    "form_diff",
    "home_gd_form",
    "away_gd_form",
    "home_h2h",
    "away_h2h",
    "home_rest_days",
    "away_rest_days",
]


def _expected_score(elo_a: float, elo_b: float) -> float:
    return 1.0 / (1.0 + 10 ** ((elo_b - elo_a) / 400))


def _result_score(ftr: str, perspective: str) -> float:
    """Return 1.0 for a win, 0.5 for a draw, 0.0 for a loss, from `perspective`."""
    if ftr == "D":
        return 0.5
    if perspective == "home":
        return 1.0 if ftr == "H" else 0.0
    return 1.0 if ftr == "A" else 0.0


def _form_points(results: deque) -> float:
    """Points-per-match over the window; 0 if no history."""
    if not results:
        return 0.0
    pts = sum(3 if r == "W" else (1 if r == "D" else 0) for r in results)
    return pts / len(results)


class FeatureBuilder:
    """Stateful builder that walks matches chronologically and emits features.

    After `fit_transform(matches_df)` returns, `self.state` holds the final
    Elo / form / h2h state, which `transform_pair()` then uses to score a
    future fixture.
    """

    def __init__(self) -> None:
        self.elo: Dict[str, float] = defaultdict(lambda: ELO_DEFAULT)
        self.form: Dict[str, deque] = defaultdict(lambda: deque(maxlen=FORM_WINDOW))
        self.gd_form: Dict[str, deque] = defaultdict(lambda: deque(maxlen=FORM_WINDOW))
        self.h2h: Dict[Tuple[str, str], List[str]] = defaultdict(list)
        self.last_match: Dict[str, pd.Timestamp] = {}

    # ------------------------------------------------------------------
    # Internal: build the feature row for a fixture between two teams on
    # `match_date`, given the CURRENT state. Does not mutate state.
    # ------------------------------------------------------------------
    def _row_for(self, home: str, away: str, match_date: pd.Timestamp) -> Dict[str, float]:
        h_elo = self.elo[home]
        a_elo = self.elo[away]

        h_form = _form_points(self.form[home])
        a_form = _form_points(self.form[away])

        h_gd = (sum(self.gd_form[home]) / len(self.gd_form[home])) if self.gd_form[home] else 0.0
        a_gd = (sum(self.gd_form[away]) / len(self.gd_form[away])) if self.gd_form[away] else 0.0

        key = tuple(sorted([home, away]))
        h2h_list = self.h2h[key]
        if h2h_list:
            home_wins = sum(1 for r in h2h_list if r == home)
            away_wins = sum(1 for r in h2h_list if r == away)
            total = len(h2h_list)
            h_h2h = home_wins / total
            a_h2h = away_wins / total
        else:
            h_h2h = a_h2h = 0.0

        h_rest = (match_date - self.last_match[home]).days if home in self.last_match else 7
        a_rest = (match_date - self.last_match[away]).days if away in self.last_match else 7
        h_rest = float(min(h_rest, 21))  # cap to avoid extreme summer-break values
        a_rest = float(min(a_rest, 21))

        return {
            "home_elo": h_elo,
            "away_elo": a_elo,
            "elo_diff": h_elo - a_elo,
            "home_form": h_form,
            "away_form": a_form,
            "form_diff": h_form - a_form,
            "home_gd_form": h_gd,
            "away_gd_form": a_gd,
            "home_h2h": h_h2h,
            "away_h2h": a_h2h,
            "home_rest_days": h_rest,
            "away_rest_days": a_rest,
        }

    # ------------------------------------------------------------------
    # Internal: apply the result of a match to the running state.
    # ------------------------------------------------------------------
    def _update(self, home: str, away: str, fthg: int, ftag: int, ftr: str,
                match_date: pd.Timestamp) -> None:
        # Elo update with home advantage baked into the expected score
        e_home = _expected_score(self.elo[home] + ELO_HOME_ADVANTAGE, self.elo[away])
        s_home = _result_score(ftr, "home")
        s_away = 1.0 - s_home if ftr != "D" else 0.5

        self.elo[home] += ELO_K * (s_home - e_home)
        self.elo[away] += ELO_K * (s_away - (1.0 - e_home))

        # Form rolling
        self.form[home].append("W" if ftr == "H" else ("D" if ftr == "D" else "L"))
        self.form[away].append("W" if ftr == "A" else ("D" if ftr == "D" else "L"))

        # Goal diff rolling (signed from each team's perspective)
        self.gd_form[home].append(fthg - ftag)
        self.gd_form[away].append(ftag - fthg)

        # Head to head: store the winner team name, or 'D' for draws
        key = tuple(sorted([home, away]))
        if ftr == "H":
            self.h2h[key].append(home)
        elif ftr == "A":
            self.h2h[key].append(away)
        else:
            self.h2h[key].append("D")

        # Last match date
        self.last_match[home] = match_date
        self.last_match[away] = match_date

    # ------------------------------------------------------------------
    # Public: walk all matches, emit feature rows + labels, return DataFrame.
    # ------------------------------------------------------------------
    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.sort_values("Date").reset_index(drop=True)
        rows: List[Dict[str, float]] = []
        labels: List[str] = []

        for _, m in df.iterrows():
            row = self._row_for(m["HomeTeam"], m["AwayTeam"], m["Date"])
            rows.append(row)
            labels.append(m["FTR"])
            self._update(m["HomeTeam"], m["AwayTeam"], int(m["FTHG"]),
                         int(m["FTAG"]), m["FTR"], m["Date"])

        out = pd.DataFrame(rows, columns=FEATURE_NAMES)
        out["target"] = labels
        return out

    # ------------------------------------------------------------------
    # Public: score a future fixture using the current state.
    # ------------------------------------------------------------------
    def transform_pair(self, home: str, away: str,
                       match_date: pd.Timestamp | None = None) -> np.ndarray:
        if match_date is None:
            match_date = pd.Timestamp.today().normalize()
        row = self._row_for(home, away, match_date)
        return np.array([row[name] for name in FEATURE_NAMES], dtype=float)

    # ------------------------------------------------------------------
    # Serialization helpers - the trainer pickles this whole object.
    # ------------------------------------------------------------------
    def state_dict(self) -> dict:
        return {
            "elo": dict(self.elo),
            "form": {k: list(v) for k, v in self.form.items()},
            "gd_form": {k: list(v) for k, v in self.gd_form.items()},
            "h2h": {f"{a}|{b}": v for (a, b), v in self.h2h.items()},
            "last_match": {k: v.isoformat() for k, v in self.last_match.items()},
        }

    @classmethod
    def from_state_dict(cls, state: dict) -> "FeatureBuilder":
        fb = cls()
        for k, v in state.get("elo", {}).items():
            fb.elo[k] = float(v)
        for k, v in state.get("form", {}).items():
            fb.form[k] = deque(v, maxlen=FORM_WINDOW)
        for k, v in state.get("gd_form", {}).items():
            fb.gd_form[k] = deque(v, maxlen=FORM_WINDOW)
        for k, v in state.get("h2h", {}).items():
            a, b = k.split("|")
            fb.h2h[(a, b)] = list(v)
        for k, v in state.get("last_match", {}).items():
            fb.last_match[k] = pd.Timestamp(v)
        return fb
