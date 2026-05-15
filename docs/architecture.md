# Architecture

This document describes MatchMind's software and system architecture at
two levels: the **system context** (what surrounds the system) and the
**building blocks** (what's inside it).

## System context

```
                       ┌──────────────────────┐
                       │   football-data      │
                       │     .co.uk           │
                       │   (CSV per season)   │
                       └──────────┬───────────┘
                                  │ HTTP GET (offline, training time)
                                  ▼
   ┌─────────────┐      ┌─────────────────────┐
   │             │      │                     │
   │  End user   │◄────►│   MatchMind         │
   │  (browser)  │ HTTP │   (web app)         │
   │             │      │                     │
   └─────────────┘      └──────────┬──────────┘
                                   │
                                   │ pickled artifacts on disk
                                   ▼
                       ┌──────────────────────┐
                       │   models/            │
                       │   ensemble.pkl       │
                       │   teams.json         │
                       │   metadata.json      │
                       └──────────────────────┘
```

**External actors and systems:**

- **End user** — a person who wants a prediction for an upcoming fixture.
  Interacts only through the React SPA in their browser.
- **football-data.co.uk** — the historical match-data provider. Touched
  only offline during training (`scripts/download_data.py`); production
  inference never makes outbound network calls.
- **Filesystem** — pickled model artifacts and JSON metadata persist
  between container restarts via the `models/` volume mount.

## Building block view

```
┌─────────────────────────────────────────────────────────────────────┐
│                       Browser (HTTPS / HTTP)                        │
└────────────────────────────────┬────────────────────────────────────┘
                                 │
┌────────────────────────────────▼────────────────────────────────────┐
│                          frontend (nginx)                           │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │   React SPA (Vite build)                                       │ │
│  │   ┌──────────┐  ┌─────────────────┐  ┌─────────────────────┐  │ │
│  │   │  App.jsx │─►│ PredictionForm  │─►│ PredictionResult    │  │ │
│  │   └────┬─────┘  └─────────────────┘  └─────────────────────┘  │ │
│  │        │                                                       │ │
│  │        ▼   api.js  (fetch wrapper, throws on !ok)              │ │
│  └────────┼───────────────────────────────────────────────────────┘ │
└───────────┼─────────────────────────────────────────────────────────┘
            │  /api/*  (proxied by nginx)
┌───────────▼─────────────────────────────────────────────────────────┐
│                       backend (uvicorn + FastAPI)                   │
│                                                                     │
│   ┌─────────────────────────────────────────────────────────────┐  │
│   │  API Layer (app/api/)                                       │  │
│   │   health.py    teams.py    predictions.py                   │  │
│   └──────────────────────────┬──────────────────────────────────┘  │
│                              │                                      │
│   ┌──────────────────────────▼──────────────────────────────────┐  │
│   │  Predictor service (app/ml/predict.py)                      │  │
│   │  • Singleton, lazy-loaded                                   │  │
│   │  • Holds Ensemble + FeatureBuilder state + teams + metadata │  │
│   └──┬─────────────────────────┬────────────────────────┬───────┘  │
│      │                         │                        │           │
│      ▼                         ▼                        ▼           │
│  ┌────────────┐   ┌─────────────────────┐   ┌──────────────────┐   │
│  │ Ensemble   │   │  FeatureBuilder     │   │ data_loader.py   │   │
│  │            │   │                     │   │                  │   │
│  │ • CatBoost │   │ • Elo per team      │   │ • CSV parser     │   │
│  │ • LightGBM │   │ • Rolling form      │   │ • Schema check   │   │
│  │ • XGBoost  │   │ • Head-to-head      │   │ • Date norm.     │   │
│  │ • avg.     │   │ • Rest days         │   │                  │   │
│  │   proba    │   │ • state_dict()      │   │                  │   │
│  └────────────┘   └─────────────────────┘   └──────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                              │
                              ▼ joblib pickle + JSON
                       ┌──────────────────┐
                       │ models/          │
                       │ • ensemble.pkl   │
                       │ • teams.json     │
                       │ • metadata.json  │
                       └──────────────────┘
```

### Components and responsibilities

| Component                | Responsibility                                                       |
| ------------------------ | -------------------------------------------------------------------- |
| **React SPA**            | Render UI, gather user input, render prediction output               |
| **api.js**               | Thin fetch wrapper; converts non-2xx into thrown `Error`             |
| **nginx**                | Serve static SPA bundle, reverse-proxy `/api/*` to backend           |
| **FastAPI routers**      | HTTP boundary, request validation via Pydantic, error mapping        |
| **Predictor singleton** | Coordinates model + feature state; entry point for `/api/predict`    |
| **Ensemble**             | Soft-voting wrapper around CatBoost + LightGBM + XGBoost             |
| **FeatureBuilder**       | Walks matches chronologically, emits no-leakage feature vectors      |
| **data_loader**          | Loads football-data.co.uk CSVs into a normalized DataFrame           |
| **train.py**             | Offline trainer; produces `ensemble.pkl` + `teams.json` + metadata   |

### Dependencies between blocks

- The **API layer** depends only on the **Predictor service** and on
  Pydantic **schemas**. It never touches files or model libraries directly.
- The **Predictor service** depends on the **Ensemble** class and the
  **FeatureBuilder** class. It is the only component that reads from disk
  at request time (and only once, on first access).
- The **Ensemble** depends on three external libraries (CatBoost,
  LightGBM, XGBoost) and on **scikit-learn**'s `LabelEncoder`. Switching
  models would touch only this file.
- The **FeatureBuilder** depends on **pandas** and on `config.py` for
  hyper-parameters (Elo K-factor, form window). No I/O happens here.
- **train.py** is the only component that imports `data_loader`. The
  runtime path does not depend on `data_loader` at all.

## Feature engineering — no leakage

For each historical match in chronological order, the FeatureBuilder:

1. Reads the **current** state (Elo, form deques, H2H, last-match) to
   produce the feature row for this match.
2. **Then** updates that state with this match's actual result.

This means the feature row for match N only ever sees information from
matches 1 … N-1. The same FeatureBuilder is pickled with the model, so at
prediction time we just call `transform_pair(home, away)` on the saved
state and feed the resulting vector to the ensemble.

## Non-functional requirements — how the architecture supports them

| NFR                  | Architectural support                                       |
| -------------------- | ----------------------------------------------------------- |
| **Latency (< 200ms)** | Model is in-process, lazy-loaded once; no DB or RPC hops    |
| **Reproducibility**  | Random seed fixed; metadata.json stores version + accuracy  |
| **No data leakage**  | FeatureBuilder chronological walk + train.py final retrain  |
| **Deployability**    | Two-container docker-compose; no external services required |
| **Maintainability** | Ensemble is one class; new model = add to `predict_proba`   |
| **Observability**    | `/api/health` exposes loaded-state + version                |

## Design decisions (ADRs in brief)

**ADR-1: Soft voting over stacking.** Stacking would add a meta-learner
layer and a held-out fold protocol. With only ~1500 training rows, the
variance of the meta-learner outweighs the benefit. Soft voting is simpler
and more robust.

**ADR-2: Elo with home advantage baked into expected score.** Tried (a)
Elo + a separate `is_home` boolean feature and (b) Elo where home
advantage shifts the *expected score* before the update. Option (b)
converged to slightly better held-out log-loss and removes the need for
the boolean feature.

**ADR-3: 5-match rolling window for form.** Tested 3, 5, 10. 5 gave the
best tradeoff between responsiveness (a team's hot streak shows up) and
noise (one fluke result doesn't dominate).

**ADR-4: Rest-days capped at 21.** Cross-season transitions otherwise
produce 90+ day rest values that confuse the gradient boosters.

**ADR-5: FastAPI over Flask.** Pydantic schema validation, automatic
OpenAPI docs at `/docs`, and async-ready transport. Negligible cost.

**ADR-6: nginx in front of the SPA.** Same image handles SPA fallback,
static-asset caching, gzip, and reverse-proxying `/api` to the backend on
the docker network. No separate API gateway needed.
