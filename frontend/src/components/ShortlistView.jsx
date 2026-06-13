import { useState } from "react";
import CandidateCard from "./CandidateCard.jsx";

export default function ShortlistView({ jobId, results, onCompare, onReset }) {
  const [selected, setSelected] = useState([]); // up to 2 names

  function toggle(name) {
    setSelected((prev) => {
      if (prev.includes(name)) return prev.filter((n) => n !== name);
      if (prev.length >= 2) return prev; // cap at 2
      return [...prev, name];
    });
  }

  const canCompare = selected.length === 2;

  if (!results.length) {
    return (
      <section className="shortlist empty">
        <p className="muted">No candidates ranked yet.</p>
        <button className="primary" onClick={onReset}>Start over</button>
      </section>
    );
  }

  return (
    <section className="shortlist">
      <div className="shortlist-head">
        <div>
          <h1>Shortlist</h1>
          <p className="sub">
            {results.length} candidates ranked. Select two to compare head-to-head.
          </p>
        </div>
        <div className="head-actions">
          <button
            className="primary"
            disabled={!canCompare}
            onClick={() => onCompare(selected)}
          >
            {canCompare
              ? `Compare ${selected[0]} vs ${selected[1]}`
              : `Compare (${selected.length}/2 selected)`}
          </button>
          <button className="ghost" onClick={onReset}>New search</button>
        </div>
      </div>

      <div className="cards">
        {results.map((c, i) => (
          <CandidateCard
            key={c.name}
            jobId={jobId}
            candidate={c}
            rank={i + 1}
            selected={selected.includes(c.name)}
            onToggleSelect={toggle}
            selectDisabled={selected.length >= 2}
          />
        ))}
      </div>
    </section>
  );
}
