import { useState } from "react";
import ScoreBars from "./ScoreBars.jsx";
import { getLearningPath, getInterviewQuestions } from "../api.js";

export default function CandidateCard({
  jobId,
  candidate,
  rank,
  selected,
  onToggleSelect,
  selectDisabled,
}) {
  const [open, setOpen] = useState(rank === 1); // top candidate opens by default

  // Lazy, independently-loaded extras. Each degrades gracefully.
  const [learning, setLearning] = useState({ state: "idle", data: null, error: null });
  const [questions, setQuestions] = useState({ state: "idle", data: null, error: null });

  async function loadLearning() {
    if (learning.state !== "idle") return;
    setLearning({ state: "loading", data: null, error: null });
    try {
      const r = await getLearningPath(jobId, candidate.name);
      setLearning({ state: "done", data: r, error: null });
    } catch (e) {
      setLearning({ state: "error", data: null, error: e.message });
    }
  }

  async function loadQuestions() {
    setQuestions({ state: "loading", data: null, error: null });
    try {
      const r = await getInterviewQuestions(jobId, candidate.name);
      setQuestions({ state: "done", data: r.questions, error: null });
    } catch (e) {
      setQuestions({ state: "error", data: null, error: e.message });
    }
  }

  function toggleOpen() {
    const next = !open;
    setOpen(next);
    if (next) loadLearning(); // fetch skill gap when the card opens
  }

  const c = candidate;

  return (
    <article className={`card ${open ? "open" : ""}`}>
      <div className="card-top">
        <label className="select" title="Select for comparison">
          <input
            type="checkbox"
            checked={selected}
            onChange={() => onToggleSelect(c.name)}
            disabled={selectDisabled && !selected}
            aria-label={`Select ${c.name} to compare`}
          />
        </label>

        <div className="rank-badge" aria-hidden="true">#{rank}</div>

        <button
          className="card-id"
          onClick={toggleOpen}
          aria-expanded={open}
        >
          <span className="cand-name">{c.name}</span>
          <span className="cand-expl">{c.explanation}</span>
        </button>

        <div
          className={`final-gauge tone-${scoreTone(c.final)}`}
          style={{ "--pct": `${Math.max(0, Math.min(100, c.final))}` }}
        >
          <div className="final-gauge-inner">
            <span className="final-num">{c.final}</span>
            <span className="final-cap">match</span>
          </div>
        </div>
      </div>

      {open && (
        <div className="card-body">
          <ScoreBars candidate={c} />

          <div className="skills-row">
            <div className="skills-col">
              <h4>Matched</h4>
              <div className="chips">
                {c.matched.length
                  ? c.matched.map((s) => (
                      <span className="chip ok" key={s}>✓ {s}</span>
                    ))
                  : <span className="muted">—</span>}
              </div>
            </div>
            <div className="skills-col">
              <h4>Missing</h4>
              <div className="chips">
                {c.missing.length
                  ? c.missing.map((s) => (
                      <span className="chip no" key={s}>✗ {s}</span>
                    ))
                  : <span className="muted">none — full coverage</span>}
              </div>
            </div>
          </div>

          {c.evidence && (
            <blockquote className="evidence">
              <span className="ev-tag">Evidence</span>
              {c.evidence}
            </blockquote>
          )}

          <div className="extra">
            <h4>Skill gap → learning path</h4>
            {learning.state === "loading" && (
              <p className="loading-line"><span className="spinner sm" /> Loading…</p>
            )}
            {learning.state === "error" && (
              <p className="soft-error">Couldn't load learning path: {learning.error}</p>
            )}
            {learning.state === "done" && (
              learning.data.learning_path.length === 0 ? (
                <p className="muted">No gaps — candidate covers every required skill.</p>
              ) : (
                <ul className="learn">
                  {learning.data.learning_path.map((item) => (
                    <li key={item.skill}>
                      <span className="chip no">✗ {item.skill}</span>
                      {item.resources.map((r) => (
                        <a key={r.url} href={r.url} target="_blank" rel="noreferrer">
                          {r.title}
                        </a>
                      ))}
                      {item.source === "llm" && <span className="tagline">AI-suggested</span>}
                    </li>
                  ))}
                </ul>
              )
            )}
          </div>

          <div className="extra">
            <div className="extra-head">
              <h4>Interview questions</h4>
              {questions.state === "idle" && (
                <button className="ghost" onClick={loadQuestions}>Generate</button>
              )}
            </div>
            {questions.state === "loading" && (
              <p className="loading-line"><span className="spinner sm" /> Generating…</p>
            )}
            {questions.state === "error" && (
              <p className="soft-error">Couldn't generate questions: {questions.error}</p>
            )}
            {questions.state === "done" && (
              questions.data.length ? (
                <ol className="questions">
                  {questions.data.map((qn, i) => <li key={i}>{qn}</li>)}
                </ol>
              ) : (
                <p className="muted">No questions returned.</p>
              )
            )}
          </div>
        </div>
      )}
    </article>
  );
}

function scoreTone(v) {
  if (v >= 75) return "high";
  if (v >= 45) return "mid";
  return "low";
}
