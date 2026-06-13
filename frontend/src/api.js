// ============================================================================
//  API CONTRACT — the single source of truth for every backend call.
//  ALL fetches go through this file. Dev: frontend :5173 -> backend :8000
//  (the backend must allow CORS from :5173).
//
//  Backend routes (FastAPI, backend/api/main.py):
//    POST /job                          {jd_text}
//        -> { job_id, jd }
//    POST /resume                       multipart: job_id (form) + file
//        -> { candidate_id, profile }
//    POST /rank                         {job_id}
//        -> { job_id, results: RankedCandidate[] }
//    GET  /results?job_id
//        -> { job_id, results: RankedCandidate[] }
//    GET  /learning-path?job_id&name
//        -> { job_id, name, missing: string[], learning_path: SkillLearning[] }
//    GET  /compare?job_id&name_a&name_b
//        -> { job_id, a: RankedCandidate, b: RankedCandidate,
//             table: FeatureRow[], verdict: string }
//    GET  /interview-questions?job_id&name
//        -> { job_id, name, questions: string[] }
//
//  RankedCandidate = {
//    name: string,
//    final: number,                 // 0-100 overall score
//    semantic: number,              // 0-100 sub-scores
//    skill: number,
//    experience: number,
//    education: number,
//    matched: string[],             // canonical skills the candidate has
//    missing: string[],             // required skills not matched
//    evidence: string,              // cited résumé chunk
//    explanation: string,           // data-filled sentence
//  }
//  SkillLearning = { skill, source: "curated"|"llm"|"none",
//                    resources: { title, url }[] }
//  FeatureRow    = { feature, a, b, winner }   // winner is a name or "tie"
// ============================================================================

const BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

async function request(path, opts) {
  let res;
  try {
    res = await fetch(BASE + path, opts);
  } catch {
    throw new Error(
      `Can't reach the backend at ${BASE}. Is it running on port 8000?`
    );
  }
  if (!res.ok) {
    let detail;
    try {
      detail = (await res.json()).detail;
    } catch {
      detail = res.statusText;
    }
    throw new Error(detail || `Request failed (${res.status})`);
  }
  return res.json();
}

const json = (body) => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

const q = (params) =>
  Object.entries(params)
    .map(([k, v]) => `${k}=${encodeURIComponent(v)}`)
    .join("&");

// --- individual endpoints --------------------------------------------------

export const createJob = (jdText) => request("/job", json({ jd_text: jdText }));

export const uploadResume = (jobId, file) => {
  const fd = new FormData();
  fd.append("job_id", jobId);
  fd.append("file", file);
  return request("/resume", { method: "POST", body: fd });
};

export const rankJob = (jobId) => request("/rank", json({ job_id: jobId }));

export const getResults = (jobId) => request(`/results?${q({ job_id: jobId })}`);

export const getLearningPath = (jobId, name) =>
  request(`/learning-path?${q({ job_id: jobId, name })}`);

export const compareCandidates = (jobId, nameA, nameB) =>
  request(`/compare?${q({ job_id: jobId, name_a: nameA, name_b: nameB })}`);

export const getInterviewQuestions = (jobId, name) =>
  request(`/interview-questions?${q({ job_id: jobId, name })}`);

// --- orchestration ---------------------------------------------------------

// Full setup pipeline: create job -> upload each résumé -> rank.
// onProgress(message) is called between steps for the loading UI.
export async function runPipeline(jdText, files, onProgress) {
  onProgress?.("Parsing job description…");
  const { job_id } = await createJob(jdText);

  for (let i = 0; i < files.length; i++) {
    onProgress?.(`Parsing résumé ${i + 1} of ${files.length}…`);
    await uploadResume(job_id, files[i]);
  }

  onProgress?.("Ranking candidates…");
  const { results } = await rankJob(job_id);
  return { jobId: job_id, results };
}
