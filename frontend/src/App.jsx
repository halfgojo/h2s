import { useState } from "react";
import SetupView from "./components/SetupView.jsx";
import ShortlistView from "./components/ShortlistView.jsx";
import CompareView from "./components/CompareView.jsx";

export default function App() {
  const [view, setView] = useState("setup"); // setup | shortlist | compare
  const [jobId, setJobId] = useState(null);
  const [results, setResults] = useState([]);
  const [comparePair, setComparePair] = useState(null); // [nameA, nameB]

  function onRanked({ jobId, results }) {
    setJobId(jobId);
    setResults(results);
    setView("shortlist");
  }

  function onCompare(pair) {
    setComparePair(pair);
    setView("compare");
  }

  function reset() {
    setJobId(null);
    setResults([]);
    setComparePair(null);
    setView("setup");
  }

  return (
    <div className="app">
      <header className="topbar">
        <button className="brand" onClick={reset} aria-label="Back to start">
          <span className="brand-mark" aria-hidden="true">◢◣</span>
          Talent&nbsp;Signal
        </button>
        <nav className="steps" aria-label="Progress">
          <span className={view === "setup" ? "step on" : "step"}>1 · Set up</span>
          <span className={view === "shortlist" ? "step on" : "step"}>2 · Shortlist</span>
          <span className={view === "compare" ? "step on" : "step"}>3 · Compare</span>
        </nav>
      </header>

      <main className="canvas">
        {view === "setup" && <SetupView onRanked={onRanked} />}
        {view === "shortlist" && (
          <ShortlistView
            jobId={jobId}
            results={results}
            onCompare={onCompare}
            onReset={reset}
          />
        )}
        {view === "compare" && (
          <CompareView
            jobId={jobId}
            pair={comparePair}
            onBack={() => setView("shortlist")}
          />
        )}
      </main>
    </div>
  );
}
