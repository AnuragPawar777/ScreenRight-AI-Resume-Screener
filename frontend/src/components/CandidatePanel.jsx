import { useEffect, useState } from "react";
import { api, educationLabel, STATUSES } from "../api.js";
import ScoreBreakdown from "./ScoreBreakdown.jsx";
import { Button, ErrorBanner, MatchBadge, Spinner, inputClass } from "./ui.jsx";

export default function CandidatePanel({ candidateId, onClose, onChanged }) {
  const [candidate, setCandidate] = useState(null);
  const [notes, setNotes] = useState("");
  const [error, setError] = useState(null);
  const [showText, setShowText] = useState(false);

  useEffect(() => {
    let active = true;
    setCandidate(null);
    setShowText(false);
    api.getCandidate(candidateId)
      .then((c) => { if (active) { setCandidate(c); setNotes(c.notes || ""); } })
      .catch((e) => active && setError(e));
    return () => { active = false; };
  }, [candidateId]);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  async function patch(changes) {
    try {
      const updated = await api.updateCandidate(candidateId, changes);
      setCandidate((c) => ({ ...c, ...updated }));
      onChanged?.();
    } catch (e) {
      setError(e);
    }
  }

  async function remove() {
    if (!confirm("Delete this candidate and their resume file?")) return;
    try {
      await api.deleteCandidate(candidateId);
      onChanged?.();
      onClose();
    } catch (e) {
      setError(e);
    }
  }

  return (
    <div className="fixed inset-0 z-40 flex justify-end bg-slate-900/30" onMouseDown={onClose}>
      <aside
        className="flex h-full w-full max-w-xl flex-col overflow-y-auto bg-white shadow-2xl"
        onMouseDown={(e) => e.stopPropagation()}
        aria-label="Candidate details"
      >
        <div className="sticky top-0 z-10 flex items-center justify-between border-b border-slate-200 bg-white px-6 py-4">
          <h2 className="text-lg font-semibold text-slate-900">Candidate</h2>
          <button onClick={onClose} className="rounded p-1 text-slate-400 hover:bg-slate-100" aria-label="Close">✕</button>
        </div>
        <div className="space-y-6 px-6 py-5">
          <ErrorBanner error={error} onDismiss={() => setError(null)} />
          {!candidate ? (
            !error && <div className="flex justify-center py-10 text-slate-500"><Spinner /></div>
          ) : (
            <>
              <div className="flex items-start justify-between gap-4">
                <div className="min-w-0">
                  <p className="truncate text-xl font-semibold text-slate-900">{candidate.name || candidate.filename}</p>
                  <p className="mt-1 space-x-3 text-sm text-slate-600">
                    {candidate.email && <a className="hover:underline" href={`mailto:${candidate.email}`}>{candidate.email}</a>}
                    {candidate.phone && <span>{candidate.phone}</span>}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    {candidate.experience_years != null ? `~${candidate.experience_years} yrs experience` : "Experience unknown"}
                    {" · "}{educationLabel(candidate.education_level)}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-3xl font-semibold tabular-nums text-slate-900">{Math.round(candidate.score)}</p>
                  <MatchBadge level={candidate.match_level} />
                </div>
              </div>

              <div>
                <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Status</p>
                <div className="flex flex-wrap gap-1.5">
                  {STATUSES.map((s) => (
                    <button
                      key={s} onClick={() => patch({ status: s })}
                      className={`rounded-full px-3 py-1 text-sm capitalize ring-1 ring-inset transition ${
                        candidate.status === s ? "bg-blue-600 text-white ring-blue-600" : "text-slate-700 ring-slate-300 hover:bg-slate-50"
                      }`}
                    >{s}</button>
                  ))}
                </div>
              </div>

              <ScoreBreakdown result={candidate} />

              <div>
                <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Recruiter notes</p>
                <textarea rows={3} className={inputClass} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Add notes…" />
                <div className="mt-2 flex justify-end">
                  <Button variant="secondary" disabled={notes === (candidate.notes || "")} onClick={() => patch({ notes })}>Save notes</Button>
                </div>
              </div>

              <div>
                <button onClick={() => setShowText((v) => !v)} className="text-sm font-medium text-blue-700 hover:underline">
                  {showText ? "Hide" : "Show"} extracted resume text
                </button>
                {showText && (
                  <pre className="mt-2 max-h-96 overflow-auto whitespace-pre-wrap rounded-md bg-slate-50 p-3 text-xs text-slate-700">{candidate.resume_text}</pre>
                )}
              </div>

              <div className="flex justify-between border-t border-slate-200 pt-4">
                <a href={api.resumeUrl(candidate.id)} className="inline-flex items-center rounded-md border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">
                  Download {candidate.filename}
                </a>
                <Button variant="danger" onClick={remove}>Delete</Button>
              </div>
            </>
          )}
        </div>
      </aside>
    </div>
  );
}
