"""Refresh the cached upcoming fixtures.

Downloads the latest fixtures CSV from football-data.co.uk, filters to
Premier League fixtures from today onward, scores each one with the
loaded model, and writes the result to models/upcoming_fixtures.json.

Usage:
    python -m scripts.refresh_fixtures
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import UPCOMING_FIXTURES_PATH  # noqa: E402
from app.ml.fixtures import (  # noqa: E402
    fetch_fixtures_csv,
    filter_upcoming_epl,
    predict_upcoming,
)
from app.ml.predict import Predictor  # noqa: E402


def main() -> None:
    print("[1/3] Loading model ...")
    predictor = Predictor.get()
    if not predictor.is_ready():
        print("ERROR: model not trained yet. Run `python -m app.ml.train` first.",
              file=sys.stderr)
        sys.exit(1)

    print("[2/3] Fetching fixtures.csv from football-data.co.uk ...")
    df = fetch_fixtures_csv()
    upcoming = filter_upcoming_epl(df)
    print(f"      {len(upcoming)} upcoming EPL fixtures found")

    print("[3/3] Scoring fixtures with current model ...")
    fixtures = predict_upcoming(predictor, upcoming)
    payload = {
        "refreshed_at": datetime.now(timezone.utc).isoformat(),
        "model_version": predictor.metadata.get("version", "unknown"),
        "fixtures": fixtures,
    }
    UPCOMING_FIXTURES_PATH.write_text(json.dumps(payload, indent=2))
    print(f"      Saved to {UPCOMING_FIXTURES_PATH}")


if __name__ == "__main__":
    main()
