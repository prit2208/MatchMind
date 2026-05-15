import { useState } from 'react'

export default function PredictionForm({ teams, onPredict, loading }) {
  const [home, setHome] = useState(teams[0] ?? '')
  const [away, setAway] = useState(teams[1] ?? '')

  const sameTeam = home && home === away
  const disabled = !home || !away || sameTeam || loading

  function submit(e) {
    e.preventDefault()
    if (disabled) return
    onPredict(home, away)
  }

  return (
    <form onSubmit={submit} className="card">
      <div className="form-grid">
        <div>
          <label htmlFor="home">Home Team</label>
          <select id="home" value={home} onChange={(e) => setHome(e.target.value)}>
            {teams.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </div>
        <div className="vs">vs</div>
        <div>
          <label htmlFor="away">Away Team</label>
          <select id="away" value={away} onChange={(e) => setAway(e.target.value)}>
            {teams.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </div>
      </div>
      <div className="predict-row">
        {sameTeam && <span className="hint">Pick two different teams</span>}
        <button type="submit" disabled={disabled}>
          {loading ? 'Predicting…' : 'Predict outcome'}
        </button>
      </div>
    </form>
  )
}
