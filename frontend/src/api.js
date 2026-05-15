// Thin wrapper around the MatchMind FastAPI backend.
// In dev, Vite proxies /api to the backend. In prod (Docker), the static
// frontend is served by nginx which proxies /api the same way.

const BASE = ''  // relative; nginx/Vite handle proxying

async function request(path, options = {}) {
  const r = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!r.ok) {
    let detail = `${r.status} ${r.statusText}`
    try {
      const body = await r.json()
      if (body.detail) detail = body.detail
    } catch (_) { /* ignore */ }
    throw new Error(detail)
  }
  return r.json()
}

export const api = {
  health: () => request('/api/health'),
  teams: () => request('/api/teams'),
  predict: (home, away) =>
    request('/api/predict', {
      method: 'POST',
      body: JSON.stringify({ home_team: home, away_team: away }),
    }),
  recent: (limit = 30) => request(`/api/matches/recent?limit=${limit}`),
  upcoming: () => request('/api/matches/upcoming'),
}
