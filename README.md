# MatchMind

An English Premier League match outcome prediction system built around a
gradient-boosting ensemble (**CatBoost + LightGBM + XGBoost** with soft
voting), served as a FastAPI backend and a React frontend.

This is the implementation deliverable for **DLMCSPSE01 — Project: Software
Engineering** at IU International University of Applied Sciences.

> **Submitted by:** Pritkumar Someshwar Limbachiya · Matr. No. 10248424
> **Course:** Project: Software Engineering (DLMCSPSE01)

---

## What it does

Three workflows in a single UI:

1. **Predict a fixture** — pick any two teams, get a 3-way probability
   distribution (Home Win / Draw / Away Win), confidence, and the top 5
   contributing features (Elo, form, head-to-head, rest days).
2. **Recent results** — the last ~50 matches the model was held out from
   during training, with predicted vs actual side by side and a live
   accuracy badge. Lets you see how good the model actually is.
3. **Upcoming fixtures** — pulls the EPL fixture list from
   football-data.co.uk and shows the model's prediction for each
   scheduled match, with a confidence bar.

Predictions come from a soft-voting ensemble of three boosting libraries.
The feature set is built chronologically so there is **no data leakage** —
each match's features only use information available before kickoff.

## Architecture (one paragraph)

A four-layer architecture: a **React + Vite** single-page app (served by
nginx in production) calls a **FastAPI** API, which uses a singleton
**predictor service** that lazy-loads a pickled **scikit-learn-style
ensemble** plus a `FeatureBuilder` state object. The state object holds the
Elo ratings, rolling-form deques, head-to-head records, and last-match
dates for every team — so scoring a future fixture is just a single
state-lookup followed by ensemble inference, with no recomputation of
historical data. See [`docs/architecture.md`](docs/architecture.md) for
the full diagrams.

## Quick start (Docker — recommended)

```bash
docker-compose up --build
```

Then open **http://localhost** in your browser. The bundled sample dataset
trains the model end-to-end so the app is functional out of the box; see
"Using real data" below to retrain on real EPL data.

## Quick start (local dev, no Docker)

You need Python 3.12+ and Node 20+.

```bash
# Backend
cd backend
pip install -r requirements.txt
python -m app.ml.train                # trains on bundled sample data
uvicorn app.main:app --reload         # http://localhost:8000

# Frontend (in another terminal)
cd frontend
npm install
npm run dev                           # http://localhost:5173
```

The Vite dev server proxies `/api/*` to `localhost:8000`, so the React app
talks to your local backend out of the box.

## Using real data

The bundled `backend/app/data/sample_seed.csv` is synthetic — it lets the
pipeline train end-to-end but won't give you realistic accuracy. To train
on real data:

```bash
cd backend
python -m scripts.download_data --seasons 2122 2223 2324 2425
python -m app.ml.train
```

This downloads four real EPL seasons from
[football-data.co.uk](https://www.football-data.co.uk/englandm.php) into
`app/data/` and retrains the ensemble. The training script prints
chronological held-out accuracy and log-loss. Realistic numbers on 3-class
EPL prediction with this feature set are in the **50–55%** range — well
above the 33% chance baseline and competitive with published baselines.

After retraining, restart the backend (or the `matchmind-backend`
container) so it reloads the new pickle.

## API reference

| Method | Path                       | Description                                    |
| ------ | -------------------------- | ---------------------------------------------- |
| GET    | `/`                        | Service info                                   |
| GET    | `/docs`                    | Auto-generated OpenAPI / Swagger UI            |
| GET    | `/api/health`              | Liveness + model-loaded flag + version         |
| GET    | `/api/teams`               | List of teams known to the trained model       |
| POST   | `/api/predict`             | Body: `{"home_team": "...", "away_team": "..."}` |
| GET    | `/api/matches/recent`      | Held-out test matches + predictions + actuals  |
| GET    | `/api/matches/upcoming`    | Cached upcoming EPL fixtures with predictions  |

A 503 from `/api/predict` means the model isn't trained yet. A 400 means
one of the team names is unknown to the trained model, or the two teams
are the same.

### Refreshing upcoming fixtures

The `/api/matches/upcoming` endpoint reads from a cached JSON file. To
refresh it with the latest fixtures from football-data.co.uk:

```bash
# Inside the backend container or your local venv
python -m scripts.refresh_fixtures
```

This downloads the master fixtures CSV, filters to Premier League games
from today onward, runs each one through the current model, and writes
the results to `models/upcoming_fixtures.json`. The UI's "Upcoming
fixtures" tab will pick this up on the next page load.

## Testing

```bash
cd backend
python -m pytest -v
```

There are 11 tests covering the FeatureBuilder (no-leakage invariant, Elo
update, state round-trip) and the public API (health, teams, prediction
happy path, unknown team, same team).

## Repository layout

```
matchmind/
├── backend/                      FastAPI service + ML pipeline
│   ├── app/
│   │   ├── api/                  HTTP routers (health, teams, predict)
│   │   ├── ml/                   Data loader, features, ensemble, train, predict
│   │   ├── data/                 Match CSVs (sample_seed.csv bundled)
│   │   ├── config.py
│   │   ├── schemas.py            Pydantic request/response shapes
│   │   └── main.py               FastAPI app entry point
│   ├── models/                   Trained pickle + teams.json + metadata.json
│   ├── scripts/                  download_data.py, train_models.py
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                     React + Vite SPA
│   ├── src/
│   │   ├── components/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   └── index.css
│   ├── nginx.conf                Production reverse proxy → backend
│   ├── Dockerfile                Multi-stage: node build + nginx serve
│   └── package.json
├── docs/                         Architecture, data, installation
├── docker-compose.yml
└── README.md
```

## Tech stack

| Layer        | Technology                                            |
| ------------ | ----------------------------------------------------- |
| ML models    | CatBoost 1.2 · LightGBM 4.5 · XGBoost 2.1             |
| Feature eng. | pandas 2.2 · numpy 1.26 · custom Elo + form + H2H     |
| Backend      | FastAPI 0.115 · uvicorn 0.32 · Pydantic 2.9           |
| Frontend     | React 18 · Vite 5                                     |
| Web server   | nginx 1.27 (production)                               |
| Container    | Docker · docker-compose                               |
| Tests        | pytest 8.3 · TestClient                               |

## License & attribution

Match data: [football-data.co.uk](https://www.football-data.co.uk) — free
for academic and non-commercial use. Source code: MIT.
# MatchMind
# MatchMind
