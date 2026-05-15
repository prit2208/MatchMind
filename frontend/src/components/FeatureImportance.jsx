// Human-readable feature names so the UI doesn't show 'home_elo' raw.
const PRETTY = {
  home_elo: 'Home Elo',
  away_elo: 'Away Elo',
  elo_diff: 'Elo Difference',
  home_form: 'Home Form (PPM)',
  away_form: 'Away Form (PPM)',
  form_diff: 'Form Difference',
  home_gd_form: 'Home Goal Diff (avg)',
  away_gd_form: 'Away Goal Diff (avg)',
  home_h2h: 'Home H2H Win Share',
  away_h2h: 'Away H2H Win Share',
  home_rest_days: 'Home Rest (days)',
  away_rest_days: 'Away Rest (days)',
}

export default function FeatureImportance({ features }) {
  if (!features?.length) return null
  return (
    <div className="features">
      {features.map((f) => (
        <div className="feature" key={f.name}>
          <div className="name">{PRETTY[f.name] ?? f.name}</div>
          <div className="value">{f.value}</div>
          <div className="imp">importance · {(f.importance * 100).toFixed(1)}%</div>
        </div>
      ))}
    </div>
  )
}
