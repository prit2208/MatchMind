import ProbabilityBar from './ProbabilityBar.jsx'
import FeatureImportance from './FeatureImportance.jsx'

export default function PredictionResult({ result }) {
  if (!result) return null
  const { home_team, away_team, predicted_label, probabilities, confidence,
          top_features, model_version } = result

  return (
    <div className="card">
      <div className="result-header">
        <div>
          <div className="outcome">{predicted_label}</div>
          <div style={{ color: 'var(--text-dim)', fontSize: 14, marginTop: 4 }}>
            {home_team} <span style={{ opacity: 0.5 }}>vs</span> {away_team}
          </div>
        </div>
        <div className="conf">
          confidence <b>{Math.round(confidence * 100)}%</b><br/>
          <span style={{ fontSize: 11 }}>model {model_version}</span>
        </div>
      </div>

      <ProbabilityBar label={`Home Win — ${home_team}`} value={probabilities.home_win} kind="home" />
      <ProbabilityBar label="Draw" value={probabilities.draw} kind="draw" />
      <ProbabilityBar label={`Away Win — ${away_team}`} value={probabilities.away_win} kind="away" />

      <div className="section-title">Top Contributing Features</div>
      <FeatureImportance features={top_features} />
    </div>
  )
}
