"""Application configuration loaded from environment variables."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "app" / "data"
MODELS_DIR = BASE_DIR / "models"

# CORS - allow the React dev server and the deployed frontend
CORS_ORIGINS = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://localhost:3000,http://localhost"
).split(",")

# Where the trained ensemble pickles live
MODEL_PATH = MODELS_DIR / "ensemble.pkl"
TEAMS_PATH = MODELS_DIR / "teams.json"
METADATA_PATH = MODELS_DIR / "metadata.json"
RECENT_PREDICTIONS_PATH = MODELS_DIR / "recent_predictions.json"
UPCOMING_FIXTURES_PATH = MODELS_DIR / "upcoming_fixtures.json"
RECENT_PATH = MODELS_DIR / "recent_predictions.json"
UPCOMING_CACHE_PATH = MODELS_DIR / "upcoming_cache.json"

# Current EPL season URL on football-data.co.uk. The site updates this
# weekly during the season; played matches have FTR filled, unplayed
# matches have empty cells.
CURRENT_SEASON_CODE = os.getenv("CURRENT_SEASON_CODE", "2526")
CURRENT_SEASON_URL = f"https://www.football-data.co.uk/mmz4281/{CURRENT_SEASON_CODE}/E0.csv"

# How long to trust a cached upcoming-fixtures snapshot (seconds)
UPCOMING_CACHE_TTL = int(os.getenv("UPCOMING_CACHE_TTL", "3600"))

# How many recent matches to use for rolling-form features
FORM_WINDOW = 5

# Elo system parameters
ELO_K = 20
ELO_HOME_ADVANTAGE = 100

# Default Elo for a team we've never seen before
ELO_DEFAULT = 1500
