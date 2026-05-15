"""Train the ensemble model and persist it to disk.

Usage (from the backend/ directory):
    python -m scripts.train_models
or:
    python -m app.ml.train --data app/data --output models

Reads all CSV files in --data, sorts by date, builds chronological features,
evaluates on a held-out chronological tail, then re-trains on the full data
and saves the model + FeatureBuilder state + teams list to --output.
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import accuracy_score, classification_report, log_loss

# Make 'app' importable when run as a script
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.config import METADATA_PATH, MODEL_PATH, MODELS_DIR, TEAMS_PATH  # noqa: E402
from app.ml.data_loader import load_directory  # noqa: E402
from app.ml.ensemble import Ensemble  # noqa: E402
from app.ml.features import FEATURE_NAMES, FeatureBuilder  # noqa: E402

warnings.filterwarnings("ignore", category=UserWarning)


def main() -> None:
    parser = argparse.ArgumentParser(description="Train MatchMind ensemble")
    parser.add_argument("--data", default="app/data", help="Directory containing season CSVs")
    parser.add_argument("--output", default=str(MODELS_DIR), help="Directory to save artifacts")
    parser.add_argument("--test-fraction", type=float, default=0.15,
                        help="Fraction of latest matches reserved for evaluation")
    args = parser.parse_args()

    data_dir = Path(args.data)
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/5] Loading match data from {data_dir} ...")
    matches = load_directory(data_dir)
    print(f"      {len(matches)} matches loaded, "
          f"{matches['Date'].min().date()} → {matches['Date'].max().date()}")

    print("[2/5] Building features chronologically ...")
    builder = FeatureBuilder()
    feats = builder.fit_transform(matches)
    X = feats[FEATURE_NAMES].to_numpy(dtype=float)
    y = feats["target"].tolist()

    # Chronological train / test split
    n_test = max(int(len(feats) * args.test_fraction), 50)
    X_train, X_test = X[:-n_test], X[-n_test:]
    y_train, y_test = y[:-n_test], y[-n_test:]
    print(f"      train: {len(X_train)} | test (chronological tail): {len(X_test)}")

    print("[3/5] Training & evaluating ensemble on chronological split ...")
    eval_model = Ensemble().fit(X_train, y_train)
    proba = eval_model.predict_proba(X_test)
    preds = eval_model.predict(X_test)
    acc = accuracy_score(y_test, preds)
    ll = log_loss(
        [eval_model.encoder.transform([t])[0] for t in y_test],
        proba,
        labels=list(range(len(eval_model.encoder.classes_))),
    )
    print(f"      held-out accuracy: {acc:.4f}")
    print(f"      held-out log loss:  {ll:.4f}")
    print()
    print(classification_report(y_test, preds, zero_division=0))

    # Capture per-match predictions on the held-out tail so the UI can
    # show "what the model would have predicted" vs "what actually happened"
    # without leakage — these matches were not in the eval_model's training set.
    test_matches = matches.iloc[-n_test:].reset_index(drop=True)
    classes = list(eval_model.encoder.classes_)  # e.g. ["A", "D", "H"]
    recent_records = []
    for i, m in test_matches.iterrows():
        p = proba[i]
        prob_map = {c: float(p[j]) for j, c in enumerate(classes)}
        predicted = preds[i]
        actual = y_test[i]
        recent_records.append({
            "date": m["Date"].date().isoformat(),
            "home_team": m["HomeTeam"],
            "away_team": m["AwayTeam"],
            "predicted": predicted,
            "actual": actual,
            "correct": predicted == actual,
            "probabilities": {
                "home_win": prob_map.get("H", 0.0),
                "draw": prob_map.get("D", 0.0),
                "away_win": prob_map.get("A", 0.0),
            },
            "score": f"{int(m['FTHG'])}-{int(m['FTAG'])}",
        })
    # Save newest first
    recent_records.sort(key=lambda r: r["date"], reverse=True)

    print("[4/5] Re-training ensemble on full dataset for production ...")
    # IMPORTANT: rebuild features from scratch so the FeatureBuilder state
    # at save time reflects EVERY match in the dataset.
    final_builder = FeatureBuilder()
    final_feats = final_builder.fit_transform(matches)
    X_full = final_feats[FEATURE_NAMES].to_numpy(dtype=float)
    y_full = final_feats["target"].tolist()
    model = Ensemble().fit(X_full, y_full)

    print(f"[5/5] Saving artifacts to {out_dir} ...")
    joblib.dump(
        {"model": model, "feature_builder_state": final_builder.state_dict()},
        out_dir / "ensemble.pkl",
    )
    teams = sorted(set(matches["HomeTeam"]).union(set(matches["AwayTeam"])))
    (out_dir / "teams.json").write_text(json.dumps(teams, indent=2))
    metadata = {
        "version": datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S"),
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "n_matches": int(len(matches)),
        "date_range": [
            matches["Date"].min().date().isoformat(),
            matches["Date"].max().date().isoformat(),
        ],
        "holdout_accuracy": float(acc),
        "holdout_log_loss": float(ll),
        "feature_names": FEATURE_NAMES,
        "models": ["CatBoost", "LightGBM", "XGBoost"],
        "teams_count": len(teams),
    }
    (out_dir / "metadata.json").write_text(json.dumps(metadata, indent=2))
    (out_dir / "recent_predictions.json").write_text(json.dumps(recent_records, indent=2))
    print(f"      ensemble.pkl, teams.json, metadata.json, recent_predictions.json saved.")
    print(f"      Production model version: {metadata['version']}")


if __name__ == "__main__":
    main()
