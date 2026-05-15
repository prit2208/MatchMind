"""Tests for the FeatureBuilder - mainly the no-leakage invariant."""
import pandas as pd
import pytest

from app.ml.features import FEATURE_NAMES, FeatureBuilder


def _toy_df():
    return pd.DataFrame([
        {"Date": pd.Timestamp("2023-08-12"), "HomeTeam": "A", "AwayTeam": "B",
         "FTHG": 2, "FTAG": 1, "FTR": "H"},
        {"Date": pd.Timestamp("2023-08-19"), "HomeTeam": "C", "AwayTeam": "A",
         "FTHG": 0, "FTAG": 0, "FTR": "D"},
        {"Date": pd.Timestamp("2023-08-26"), "HomeTeam": "B", "AwayTeam": "C",
         "FTHG": 1, "FTAG": 3, "FTR": "A"},
    ])


def test_first_match_uses_defaults():
    fb = FeatureBuilder()
    feats = fb.fit_transform(_toy_df())
    first = feats.iloc[0]
    # Before any history exists both teams have default Elo
    assert first["home_elo"] == pytest.approx(1500.0)
    assert first["away_elo"] == pytest.approx(1500.0)
    assert first["elo_diff"] == pytest.approx(0.0)
    assert first["home_form"] == pytest.approx(0.0)
    assert first["away_form"] == pytest.approx(0.0)


def test_elo_moves_after_home_win():
    fb = FeatureBuilder()
    fb.fit_transform(_toy_df())
    # A won at home in match 1, so A's Elo should exceed default
    assert fb.elo["A"] > 1500.0
    assert fb.elo["B"] < 1500.0


def test_feature_count_matches_schema():
    fb = FeatureBuilder()
    feats = fb.fit_transform(_toy_df())
    assert list(feats.columns) == FEATURE_NAMES + ["target"]
    assert len(feats) == 3


def test_transform_pair_returns_correct_shape():
    fb = FeatureBuilder()
    fb.fit_transform(_toy_df())
    x = fb.transform_pair("A", "B")
    assert x.shape == (len(FEATURE_NAMES),)


def test_state_roundtrip():
    fb = FeatureBuilder()
    fb.fit_transform(_toy_df())
    state = fb.state_dict()
    fb2 = FeatureBuilder.from_state_dict(state)
    assert fb2.elo["A"] == pytest.approx(fb.elo["A"])
    assert fb2.elo["B"] == pytest.approx(fb.elo["B"])
