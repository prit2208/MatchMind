# Data Setup

MatchMind trains on historical EPL match results from
[football-data.co.uk](https://www.football-data.co.uk/englandm.php).
This document explains how the data flows from raw CSV to trained model.

## What ships with the project

A single file: **`backend/app/data/sample_seed.csv`** with 380 synthetic
match rows in football-data.co.uk's schema. It exists so the pipeline
trains end-to-end out of the box, but the held-out accuracy on synthetic
data is meaningless. Replace it with real data before evaluating.

## Getting real data

```bash
cd backend
python -m scripts.download_data --seasons 2122 2223 2324 2425 --out app/data
```

This downloads four CSVs (one per season) into `backend/app/data/`. The
file names follow the pattern `E0_<YY1><YY2>.csv` — e.g. `E0_2324.csv`
for the 2023/24 season.

Add more seasons by appending more season codes; remove the bundled
`sample_seed.csv` if you don't want it mixed in.

## CSV format

football-data.co.uk publishes ~60 columns per match (betting odds, shot
stats, half-time scores, referee names, etc.). MatchMind's data loader
only requires six:

| Column      | Type    | Notes                                         |
| ----------- | ------- | --------------------------------------------- |
| `Date`      | date    | `DD/MM/YY` or `DD/MM/YYYY` — both supported   |
| `HomeTeam`  | string  | Trimmed and used verbatim as the team key     |
| `AwayTeam`  | string  | Same                                          |
| `FTHG`      | int     | Full-time home goals                          |
| `FTAG`      | int     | Full-time away goals                          |
| `FTR`       | string  | Full-time result — must be `H`, `D`, or `A`   |

Any other columns are ignored. The loader rejects rows where required
fields are missing or `FTR` is not one of the three valid values.

## Re-training after a data refresh

```bash
cd backend
python -m app.ml.train
```

This:

1. Loads every CSV in `app/data/`.
2. Sorts all matches chronologically across seasons.
3. Walks them through the FeatureBuilder, building per-match feature
   rows that only use information from prior matches.
4. Holds out the last 15% of matches (chronological tail, not random)
   for evaluation, prints accuracy + classification report + log-loss.
5. Re-fits the ensemble on the full dataset.
6. Writes `models/ensemble.pkl`, `models/teams.json`, and
   `models/metadata.json`.

Restart the backend (or the `matchmind-backend` container) so the
predictor reloads the new pickle.

## What the training output should look like (real data)

On four real seasons (~1520 matches), expect roughly:

```
held-out accuracy: 0.52 - 0.55
held-out log loss:  1.00 - 1.05
```

For context:

| Baseline                       | Accuracy |
| ------------------------------ | -------- |
| Random guessing (3-class)      | 33%      |
| Always predict "Home Win"      | ~45%     |
| Bookmaker implied probabilities | ~53%     |
| MatchMind (this project)       | 52-55%   |

The benchmark to compare against is bookmaker accuracy, which is what
professional models target — getting close to that on a single
gradient-boosting ensemble with twelve hand-crafted features is a
respectable result.

## Adding new feature signals

The FeatureBuilder's surface is intentionally small: one method to read
the current state for a fixture, one method to update the state with a
match result. To add a new feature:

1. Add a key to `FEATURE_NAMES` in `app/ml/features.py`.
2. Compute the value inside `_row_for()` from the current state.
3. Update the state inside `_update()` if the new feature is stateful
   (e.g. a rolling stat). Skip this step if the feature is purely
   derived from inputs already in state (like `elo_diff`).
4. Add a serialization key in `state_dict()` and `from_state_dict()` if
   the new feature carries its own state.
5. Re-train. The pickle format is versioned by the model metadata's
   `version` string, so old pickles automatically become invalid against
   new code (they'll fail at unpickling, which is the desired behaviour).

The frontend's `PRETTY` map in `components/FeatureImportance.jsx` should
also get a human-readable label for the new feature.
