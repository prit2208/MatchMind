export default function ProbabilityBar({ label, value, kind }) {
  const pct = Math.round(value * 100)
  return (
    <div className={`prob-bar ${kind}`}>
      <div className="row">
        <span>{label}</span>
        <b>{pct}%</b>
      </div>
      <div className="track">
        <div className="fill" style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}
