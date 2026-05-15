import { useEffect, useState } from 'react'
import { api } from './api.js'
import PredictionForm from './components/PredictionForm.jsx'
import PredictionResult from './components/PredictionResult.jsx'
import RecentMatches from './components/RecentMatches.jsx'
import UpcomingFixtures from './components/UpcomingFixtures.jsx'
import Tabs from './components/Tabs.jsx'

const TABS = [
  { key: 'predict',  label: 'Predict a fixture' },
  { key: 'recent',   label: 'Recent results' },
  { key: 'upcoming', label: 'Upcoming fixtures' },
]

export default function App() {
  const [health, setHealth] = useState(null)
  const [teams, setTeams] = useState([])
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [tab, setTab] = useState('predict')

  useEffect(() => {
    Promise.all([api.health(), api.teams()])
      .then(([h, t]) => {
        setHealth(h)
        setTeams(t.teams)
      })
      .catch((e) => setError(e.message))
  }, [])

  async function onPredict(home, away) {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const r = await api.predict(home, away)
      setResult(r)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container">
      <header className="header">
        <h1>
          MatchMind
          <span className="tag">v1.1</span>
        </h1>
        <p>
          Gradient-boosting ensemble — CatBoost · LightGBM · XGBoost — for
          English Premier League match outcome prediction.
        </p>
      </header>

      <Tabs tabs={TABS} active={tab} onChange={setTab} />

      {error && tab === 'predict' && <div className="card error">{error}</div>}

      {tab === 'predict' && (
        <>
          {teams.length === 0 && !error && (
            <div className="card" style={{ color: 'var(--text-dim)' }}>Loading teams…</div>
          )}
          {teams.length > 0 && (
            <>
              <PredictionForm teams={teams} onPredict={onPredict} loading={loading} />
              {result && <PredictionResult result={result} />}
            </>
          )}
        </>
      )}

      {tab === 'recent' && <RecentMatches />}
      {tab === 'upcoming' && <UpcomingFixtures />}

      <footer className="footer">
        Trained on {health?.teams_count ?? '–'} teams · model{' '}
        <code>{health?.model_version ?? 'n/a'}</code> · API <code>/api/health</code>
      </footer>
    </div>
  )
}
