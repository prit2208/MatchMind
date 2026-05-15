import { useEffect, useState } from 'react'
import { api } from '../api.js'

export default function UpcomingFixtures() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.upcoming()
      .then(setData)
      .catch((e) => setError(e.message))
  }, [])

  if (error) return <div className="card error">{error}</div>
  if (!data) return <div className="card" style={{ color: 'var(--text-dim)' }}>Loading fixtures…</div>

  if (data.fixtures.length === 0) {
    return (
      <div className="card" style={{ color: 'var(--text-dim)' }}>
        <div className="outcome" style={{ fontSize: 18, marginBottom: 8 }}>No upcoming fixtures cached</div>
        <p style={{ margin: 0 }}>
          Run <code style={{ background: 'var(--bg-elev)', padding: '2px 6px', borderRadius: 4 }}>
            python -m scripts.refresh_fixtures
          </code> inside the backend container or venv to fetch the latest
          Premier League fixtures from football-data.co.uk.
        </p>
      </div>
    )
  }

  return (
    <div className="card">
      <div className="result-header">
        <div>
          <div className="outcome" style={{ fontSize: 18 }}>Upcoming Fixtures</div>
          <div style={{ color: 'var(--text-dim)', fontSize: 13, marginTop: 4 }}>
            {data.fixtures.length} scheduled · refreshed{' '}
            {data.refreshed_at ? new Date(data.refreshed_at).toLocaleString() : '—'}
          </div>
        </div>
      </div>

      <table className="matches-table">
        <thead>
          <tr>
            <th>Date</th>
            <th>Home</th>
            <th></th>
            <th>Away</th>
            <th>Predicted</th>
            <th>Confidence</th>
          </tr>
        </thead>
        <tbody>
          {data.fixtures.map((f, i) => (
            <tr key={`${f.date}-${i}`}>
              <td className="dim">
                {f.date}
                {f.time ? <div style={{ fontSize: 11 }}>{f.time}</div> : null}
              </td>
              <td className="strong">{f.home_team}</td>
              <td className="dim score">vs</td>
              <td className="strong">{f.away_team}</td>
              {f.predicted ? (
                <>
                  <td>{f.predicted_label}</td>
                  <td>
                    <ConfidenceBar value={f.confidence} />
                  </td>
                </>
              ) : (
                <td colSpan={2} className="dim" style={{ fontSize: 12 }}>
                  {f.note ?? 'unavailable'}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function ConfidenceBar({ value }) {
  const pct = Math.round(value * 100)
  const color = pct >= 60 ? 'var(--success)' : pct >= 40 ? 'var(--warning)' : 'var(--danger)'
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      <div style={{ flex: 1, height: 6, background: 'var(--bg-elev)', borderRadius: 999 }}>
        <div style={{ width: `${pct}%`, height: '100%', background: color, borderRadius: 999 }} />
      </div>
      <span style={{ minWidth: 36, textAlign: 'right', fontSize: 13 }}>{pct}%</span>
    </div>
  )
}
