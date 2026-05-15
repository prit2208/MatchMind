# Installation & Run Guide

## Prerequisites

| Tool            | Version  | Why                          |
| --------------- | -------- | ---------------------------- |
| Docker          | 24+      | Recommended deployment path  |
| docker-compose  | 2.20+    | Multi-container orchestration |
| Python          | 3.12+    | Local backend dev (optional) |
| Node.js         | 20+      | Local frontend dev (optional) |
| Git             | any      | Cloning the repo             |

You only need Docker + docker-compose for the recommended path. Python and
Node are only required if you want to develop without containers.

## Option A — Docker (recommended)

```bash
git clone https://github.com/pritkumar-limbachiya/matchmind.git
cd matchmind
docker-compose up --build
```

Wait for both containers to show as healthy (about 60-90 seconds on first
build because dependencies are downloaded). Then open
**http://localhost** in your browser.

To stop:

```bash
docker-compose down
```

To rebuild after code changes:

```bash
docker-compose up --build --force-recreate
```

## Option B — Local without Docker

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Train on the bundled sample data (takes ~10 seconds)
python -m app.ml.train

# Start the API
uvicorn app.main:app --reload
```

The backend is now at **http://localhost:8000** with Swagger UI at
**http://localhost:8000/docs**.

### 2. Frontend (in a separate terminal)

```bash
cd frontend
npm install
npm run dev
```

The frontend is now at **http://localhost:5173**. Vite's dev server
proxies `/api/*` to `localhost:8000` automatically, so the app works
out of the box.

## Option C — Cloud hosting

The project is designed to deploy to any container host that supports
docker-compose or individual Docker containers:

- **Google Cloud Run** — push backend and frontend images to Artifact
  Registry, deploy each as a separate Cloud Run service, set the
  frontend's `VITE_API_URL` env var to the backend's public URL.
- **AWS ECS / Fargate** — same pattern; an Application Load Balancer
  routes `/api/*` to the backend service and `/*` to the frontend service.
- **Render / Railway / Fly.io** — both Dockerfiles work as-is.

Whichever host you choose, only port 80 (frontend) needs to be public.
The backend talks to the frontend only over the internal docker network.

## Verifying everything works

After startup, hit these in order:

1. **http://localhost/** — UI loads with two team dropdowns
2. **http://localhost/api/health** — returns `{"status":"ok","model_loaded":true,...}`
3. **http://localhost/api/teams** — returns the team list
4. Pick two teams in the UI, click **Predict outcome**

If `model_loaded` is `false` in the health response, the model wasn't
trained inside the container. Rebuild:

```bash
docker-compose down -v
docker-compose up --build
```

The Dockerfile copies the pre-trained `models/` directory into the image,
so this only happens if you accidentally cleared the volume.

## Running the test suite

```bash
cd backend
python -m pytest -v
```

Eleven tests should pass, covering the FeatureBuilder invariants (no
leakage, Elo updates, state round-trip) and the public API surface
(health, teams, predict happy path, unknown team error, same team error).
