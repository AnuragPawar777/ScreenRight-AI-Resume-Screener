import { useEffect, useState } from "react";
import { api } from "../api.js";
import BarChart from "../components/BarChart.jsx";
import { Card, ErrorBanner, Spinner, inputClass } from "../components/ui.jsx";

// Ordinal blue ramp (steps 600 → 250 of the validated sequential hue): later
// funnel stages are lighter. The lightest step still clears 2:1 on white.
const FUNNEL_RAMP = ["#1757ac", "#2370cd", "#338ced", "#84b9f3"];

function Stat({ label, value, hint }) {
  return (
    <Card className="p-5">
      <p className="text-sm text-slate-500">{label}</p>
      <p className="mt-1 text-3xl font-semibold tabular-nums text-slate-900">{value}</p>
      {hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
    </Card>
  );
}

export default function AnalyticsPage() {
  const [jobs, setJobs] = useState([]);
  const [jobId, setJobId] = useState("");
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => { api.listJobs().then(setJobs).catch(setError); }, []);
  useEffect(() => {
    setData(null);
    api.analytics(jobId || undefined).then(setData).catch(setError);
  }, [jobId]);

  const shortlistRate = data?.total_candidates
    ? Math.round((data.funnel[1].count / data.total_candidates) * 100)
    : null;

  return (
    <>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Analytics</h1>
          <p className="text-sm text-slate-500">Hiring funnel, score distribution and skill insights.</p>
        </div>
        <select className={`${inputClass} w-64`} value={jobId} onChange={(e) => setJobId(e.target.value)} aria-label="Job">
          <option value="">All jobs</option>
          {jobs.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
        </select>
      </div>
      <ErrorBanner error={error} onDismiss={() => setError(null)} />

      {!data ? (
        <div className="flex justify-center py-16 text-slate-500"><Spinner /></div>
      ) : (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Stat label="Candidates" value={data.total_candidates.toLocaleString()} hint={jobId ? undefined : `across ${data.total_jobs} job(s)`} />
            <Stat label="Average score" value={data.avg_score == null ? "—" : Math.round(data.avg_score)} hint="out of 100" />
            <Stat label="Strong matches" value={data.match_levels.Strong} hint={`${data.match_levels.Moderate} moderate · ${data.match_levels.Weak} weak`} />
            <Stat label="Shortlist rate" value={shortlistRate == null ? "—" : `${shortlistRate}%`} hint={`${data.status_counts.hired} hired · ${data.status_counts.rejected} rejected`} />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <BarChart
              title="Hiring funnel"
              subtitle="Candidates who reached each stage"
              data={data.total_candidates ? data.funnel : []}
              labelKey="stage"
              colors={FUNNEL_RAMP}
              valueLabel="Candidates"
              showShare={false}
            />
            <BarChart
              title="Score distribution"
              subtitle="Number of candidates per overall-score band"
              data={data.total_candidates ? data.score_distribution : []}
              labelKey="range"
              valueLabel="Candidates"
            />
            <BarChart
              title="Most common skills"
              subtitle="Skills detected across candidate resumes"
              data={data.top_skills}
              labelKey="skill"
              valueLabel="Candidates"
            />
            <BarChart
              title="Most frequently missing skills"
              subtitle="Required skills candidates lacked — a signal for sourcing or JD tuning"
              data={data.top_missing_skills}
              labelKey="skill"
              valueLabel="Candidates"
            />
          </div>
        </div>
      )}
    </>
  );
}
