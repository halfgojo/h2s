import { useState } from "react";
import { runPipeline } from "../api.js";

// Inline sample JD so the demo can start in one click. Mirrors
// data/demo_jd.txt — keep the two in sync if you edit either.
const SAMPLE_JD = `Senior Backend Engineer (Python)

We are hiring a senior backend engineer to own and scale the REST APIs behind
our product. You will design services, mentor engineers, and drive our cloud
infrastructure.

Requirements:
- 4+ years of professional backend development in Python.
- Strong, hands-on experience with Django and the Django REST Framework.
- Must have production experience deploying services on AWS (EC2, S3, RDS).
- Solid REST API design and relational databases (PostgreSQL).
- Bachelor's degree in Computer Science or equivalent.

Nice to have:
- Docker and containerized deployments are a plus.
- Some React for occasional frontend work is a bonus.`;

export default function SetupView({ onRanked }) {
  const [jdText, setJdText] = useState("");
  const [files, setFiles] = useState([]);
  const [status, setStatus] = useState(null); // progress message while running
  const [error, setError] = useState(null);

  const busy = status !== null;
  const canRank = jdText.trim().length > 0 && files.length > 0 && !busy;

  async function handleRank() {
    setError(null);
    setStatus("Starting…");
    try {
      const out = await runPipeline(jdText, files, setStatus);
      onRanked(out);
    } catch (e) {
      setError(e.message);
      setStatus(null);
    }
  }

  return (
    <section className="setup">
      <div className="hero">
        <h1>Rank candidates by signal, not keywords.</h1>
        <p className="sub">
          Paste a job description, drop in résumés, and get an explainable,
          evidence-grounded shortlist.
        </p>
      </div>

      <div className="setup-grid">
        <div className="panel">
          <div className="panel-head">
            <h2>Job description</h2>
            <button
              className="ghost"
              onClick={() => setJdText(SAMPLE_JD)}
              disabled={busy}
            >
              Load sample
            </button>
          </div>
          <textarea
            className="jd-input"
            placeholder="Paste the job description here…"
            value={jdText}
            onChange={(e) => setJdText(e.target.value)}
            disabled={busy}
            rows={14}
          />
        </div>

        <div className="panel">
          <div className="panel-head">
            <h2>Résumés</h2>
            <span className="count">{files.length} selected</span>
          </div>

          <label className={busy ? "dropzone disabled" : "dropzone"}>
            <input
              type="file"
              multiple
              accept=".txt,.pdf,.docx"
              disabled={busy}
              onChange={(e) => setFiles(Array.from(e.target.files))}
            />
            <span className="dz-icon" aria-hidden="true">⬆</span>
            <span>
              {files.length
                ? "Add or replace files"
                : "Choose résumé files (.txt, .pdf, .docx)"}
            </span>
          </label>

          {files.length > 0 && (
            <ul className="filelist">
              {files.map((f) => (
                <li key={f.name}>
                  <span className="dot" aria-hidden="true">•</span>
                  {f.name}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="actions">
        <button className="primary" onClick={handleRank} disabled={!canRank}>
          {busy ? "Working…" : "Rank candidates"}
        </button>
        {busy && (
          <span className="progress" role="status">
            <span className="spinner" aria-hidden="true" />
            {status}
          </span>
        )}
      </div>

      {error && (
        <div className="error-banner" role="alert">
          <strong>Couldn't finish ranking.</strong> {error}
        </div>
      )}
    </section>
  );
}
