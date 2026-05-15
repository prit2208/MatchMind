"""Load and normalize football-data.co.uk match CSV files.

The football-data.co.uk EPL CSVs (file 'E0') use these key columns:
    Date, HomeTeam, AwayTeam, FTHG (full-time home goals),
    FTAG (full-time away goals), FTR (full-time result: H, D, A),
    plus betting odds and shot stats we don't need for the base model.

This module loads one or more such CSVs, normalizes them, and returns a
clean DataFrame sorted by date.
"""
from pathlib import Path
from typing import List, Union

import pandas as pd

REQUIRED_COLUMNS = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"]


def _parse_date(series: pd.Series) -> pd.Series:
    """football-data.co.uk uses DD/MM/YY or DD/MM/YYYY across seasons."""
    return pd.to_datetime(series, format="mixed", dayfirst=True, errors="coerce")


def load_csv(path: Union[str, Path]) -> pd.DataFrame:
    """Load a single football-data.co.uk CSV and return a normalized DataFrame."""
    df = pd.read_csv(path, encoding="latin-1")

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"{path} is missing required columns: {missing}")

    df = df[REQUIRED_COLUMNS].copy()
    df["Date"] = _parse_date(df["Date"])
    df = df.dropna(subset=["Date", "HomeTeam", "AwayTeam", "FTR"])
    df["FTHG"] = pd.to_numeric(df["FTHG"], errors="coerce").fillna(0).astype(int)
    df["FTAG"] = pd.to_numeric(df["FTAG"], errors="coerce").fillna(0).astype(int)
    df["HomeTeam"] = df["HomeTeam"].astype(str).str.strip()
    df["AwayTeam"] = df["AwayTeam"].astype(str).str.strip()
    df["FTR"] = df["FTR"].astype(str).str.strip().str.upper()
    df = df[df["FTR"].isin(["H", "D", "A"])]

    return df.sort_values("Date").reset_index(drop=True)


def load_multi_csv(paths: List[Union[str, Path]]) -> pd.DataFrame:
    """Load and concatenate multiple season CSVs into a single sorted DataFrame."""
    if not paths:
        raise ValueError("No CSV paths provided")
    frames = [load_csv(p) for p in paths]
    out = pd.concat(frames, ignore_index=True)
    return out.sort_values("Date").reset_index(drop=True)


def load_directory(directory: Union[str, Path], pattern: str = "*.csv") -> pd.DataFrame:
    """Load every CSV in a directory and concatenate."""
    directory = Path(directory)
    paths = sorted(directory.glob(pattern))
    if not paths:
        raise FileNotFoundError(f"No CSVs matching {pattern} in {directory}")
    return load_multi_csv(paths)
