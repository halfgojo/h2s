// The four-signal instrument gauges — the signature visual element.
// Renders one horizontal gauge per sub-score, weighted labels included.

const SIGNALS = [
  { key: "semantic", label: "Semantic", weight: "40%" },
  { key: "skill", label: "Skills", weight: "30%" },
  { key: "experience", label: "Experience", weight: "20%" },
  { key: "education", label: "Education", weight: "10%" },
];

function tone(v) {
  if (v >= 75) return "high";
  if (v >= 45) return "mid";
  return "low";
}

export default function ScoreBars({ candidate }) {
  return (
    <div className="gauges">
      {SIGNALS.map(({ key, label, weight }) => {
        const v = candidate[key] ?? 0;
        return (
          <div className="gauge" key={key}>
            <div className="gauge-head">
              <span className="gauge-label">{label}</span>
              <span className="gauge-weight">{weight}</span>
              <span className="gauge-val">{v}</span>
            </div>
            <div
              className="gauge-track"
              role="meter"
              aria-valuenow={v}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-label={`${label} score ${v} of 100`}
            >
              <span
                className={`gauge-fill ${tone(v)}`}
                style={{ width: `${Math.max(0, Math.min(100, v))}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
