import { useEffect, useState } from 'react'
import { api } from '../api.js'

const LABEL = { H: 'Home', D: 'Draw', A: 'Away' }

export default function RecentMatches() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.recent(50)
      .then(setData)
      .catch((e) => setError(e.message))
  }, [])

  if (error) return <div className="card error">{error}</div>
  if (!data) return <div className="card" style={{ color: 'var(--text-dim)' }}>Loading recent matches…</div>
  if (data.matches.length === 0) {
    return (
      <div className="card" style={{ color: 'var(--text-dim)' }}>
        No recent predictions saved yet. Retrain the model to populate this view.
      </div>
    )
  }

  const pct = Math.round(data.accuracy * 100)
  const accColor = pct >= 50 ? 'var(--success)' : pct >= 40 ? 'var(--warning)' : 'var(--danger)'

  return (
    <div className="card">
      <div className="result-header">
        <div>
          <div className="outcome" style={{ fontSize: 18 }}>Recent Predictions</div>
          <div style={{ color: 'var(--text-dim)', fontSize: 13, marginTop: 4 }}>
            Held-out test set — the model did <i>not</i> see these during training
          </div>
        </div>
        <div style={{ textAlign: 'right' }}>
          <div style={{ fontSize: 26, fontWeight: 700, color: accColor }}>
            {pct}%
          </div>
          <div style={{ fontSize: 12, color: 'var(--text-dim)' }}>
            {data.correct}/{data.total} correct
          </div>
        </div>
      </div>

      <table className="matches-table">
        <thead>
          <tr>
            <th>Date</th>
            <th>Home</th>
            <th>Score</th>
            <th>Away</th>
            <th>Predicted</th>
            <th>Actual</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {data.matches.map((m, i) => (
            <tr key={`${m.date}-${i}`}>
              <td className="dim">{m.date}</td>
              <td className="strong">{m.home_team}</td>
              <td className="dim score">{m.score}</td>
              <td className="strong">{m.away_team}</td>
              <td>{LABEL[m.predicted]}</td>
              <td className={m.actual === 'H' ? 'home-c' : m.actual === 'A' ? 'away-c' : 'draw-c'}>
                {LABEL[m.actual]}
              </td>
              <td className={`tick ${m.correct ? 'ok' : 'bad'}`}>
                {m.correct ? '✓' : '✗'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
