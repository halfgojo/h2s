import { useEffect, useState } from "react";
import { compareCandidates } from "../api.js";

export default function CompareView({ jobId, pair, onBack }) {
  const [state, setState] = useState({ status: "loading", data: null, error: null });

  useEffect(() => {
    let active = true;
    setState({ status: "loading", data: null, error: null });
    compareCandidates(jobId, pair[0], pair[1])
      .then((d) => active && setState({ status: "done", data: d, error: null }))
      .catch((e) => active && setState({ status: "error", data: null, error: e.message }));
    return () => {
      active = false;
    };
  }, [jobId, pair]);

  return (
    <section className="compare">
      <div className="compare-head">
        <button className="ghost" onClick={onBack}>← Back to shortlist</button>
        <h1>Head to head</h1>
      </div>

      {state.status === "loading" && (
        <p className="loading-line"><span className="spinner" /> Comparing…</p>
      )}

      {state.status === "error" && (
        <div className="error-banner" role="alert">
          <strong>Couldn't load comparison.</strong> {state.error}
        </div>
      )}

      {state.status === "done" && (
        <>
          <div className="verdict" role="status">
            <span className="verdict-tag">Verdict</span>
            {state.data.verdict}
          </div>

          <div className="table-wrap">
          <table className="cmp-table">
            <thead>
              <tr>
                <th>Signal</th>
                <th>{state.data.a.name}</th>
                <th>{state.data.b.name}</th>
                <th>Edge</th>
              </tr>
            </thead>
            <tbody>
              {state.data.table.map((row) => (
                <tr key={row.feature}>
                  <th scope="row">{row.feature}</th>
                  <td className={edgeClass(row.winner, state.data.a.name)}>{row.a}</td>
                  <td className={edgeClass(row.winner, state.data.b.name)}>{row.b}</td>
                  <td className="edge">
                    {row.winner === "tie" ? "—" : row.winner}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
        </>
      )}
    </section>
  );
}

function edgeClass(winner, name) {
  return winner === name ? "win" : "";
}
