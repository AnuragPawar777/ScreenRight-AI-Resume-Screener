import { useState } from "react";
import { api, educationLabel, EDUCATION_LEVELS } from "../api.js";
import Dropzone from "../components/Dropzone.jsx";
import ScoreBreakdown from "../components/ScoreBreakdown.jsx";
import { Button, Card, ErrorBanner, Field, MatchBadge, inputClass } from "../components/ui.jsx";

export default function QuickScorePage() {
  const [file, setFile] = useState(null);
  const [jobDesc, setJobDesc] = useState("");
  const [skills, setSkills] = useState("");
  const [minExp, setMinExp] = useState("");
  const [education, setEducation] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function submit(e) {
    e.preventDefault();
    if (!file) return setError(new Error("Choose a resume file first."));
    setLoading(true);
    setError(null);
    try {
      setResult(await api.quickScore(file, {
        job_desc: jobDesc,
        required_skills: skills,
        min_experience_years: minExp,
        education_level: education,
      }));
    } catch (err) {
      setError(err);
      setResult(null);
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Quick score</h1>
      <p className="mb-6 text-sm text-slate-500">Check one resume against a job description. Nothing is stored.</p>
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <form onSubmit={submit} className="space-y-4">
            <Dropzone multiple={false} onFiles={([f]) => setFile(f)} label={file ? `Selected: ${file.name}` : "Drop a resume or click to browse"} />
            <Field label="Job description">
              <textarea required rows={7} className={inputClass} value={jobDesc} onChange={(e) => setJobDesc(e.target.value)} placeholder="Paste the job description…" />
            </Field>
            <Field label="Required skills" hint="Optional, comma-separated. Inferred from the description if empty.">
              <input className={inputClass} value={skills} onChange={(e) => setSkills(e.target.value)} />
            </Field>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Minimum experience (years)">
                <input type="number" min={0} max={50} step={0.5} className={inputClass} value={minExp} onChange={(e) => setMinExp(e.target.value)} />
              </Field>
              <Field label="Minimum education">
                <select className={inputClass} value={education} onChange={(e) => setEducation(e.target.value)}>
                  <option value="">Not required</option>
                  {EDUCATION_LEVELS.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
                </select>
              </Field>
            </div>
            <Button type="submit" disabled={loading} className="w-full">{loading ? "Analysing…" : "Score resume"}</Button>
          </form>
        </Card>

        <div>
          <ErrorBanner error={error} onDismiss={() => setError(null)} />
          {result ? (
            <Card className="p-5">
              <div className="mb-5 flex items-start justify-between gap-4 border-b border-slate-100 pb-4">
                <div>
                  <p className="text-lg font-semibold text-slate-900">{result.name || file?.name}</p>
                  <p className="text-sm text-slate-500">{[result.email, result.phone].filter(Boolean).join(" · ")}</p>
                  <p className="mt-1 text-xs text-slate-500">
                    {result.experience_years != null ? `~${result.experience_years} yrs experience` : "Experience unknown"} · {educationLabel(result.education_level)}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-4xl font-semibold tabular-nums text-slate-900">{Math.round(result.score)}</p>
                  <MatchBadge level={result.match_level} />
                </div>
              </div>
              <ScoreBreakdown result={result} />
            </Card>
          ) : (
            <div className="flex h-full min-h-64 items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white p-6 text-center text-sm text-slate-500">
              Results appear here: an overall fit score, a per-criterion breakdown, matched and missing skills, and the reasoning.
            </div>
          )}
        </div>
      </div>
    </>
  );
}
