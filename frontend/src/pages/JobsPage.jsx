import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";
import JobForm from "../components/JobForm.jsx";
import Modal from "../components/Modal.jsx";
import { Button, Card, EmptyState, ErrorBanner, Spinner } from "../components/ui.jsx";

export default function JobsPage() {
  const [jobs, setJobs] = useState(null);
  const [error, setError] = useState(null);
  const [creating, setCreating] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    api.listJobs().then(setJobs).catch((e) => { setError(e); setJobs([]); });
  }, []);

  async function create(payload) {
    try {
      const job = await api.createJob(payload);
      navigate(`/jobs/${job.id}`);
    } catch (e) {
      setError(e);
      setCreating(false);
    }
  }

  return (
    <>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Job openings</h1>
          <p className="text-sm text-slate-500">Create a job, upload resumes, and get an explainable ranked shortlist.</p>
        </div>
        <Button onClick={() => setCreating(true)}>+ New job</Button>
      </div>
      <ErrorBanner error={error} onDismiss={() => setError(null)} />

      {jobs === null ? (
        <div className="flex justify-center py-16 text-slate-500"><Spinner /></div>
      ) : jobs.length === 0 ? (
        <EmptyState title="No jobs yet">
          Create your first job opening to start screening resumes.
          <div className="mt-4"><Button onClick={() => setCreating(true)}>+ New job</Button></div>
        </EmptyState>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {jobs.map((job) => (
            <Link key={job.id} to={`/jobs/${job.id}`} className="group">
              <Card className="flex h-full flex-col p-5 transition group-hover:border-blue-300 group-hover:shadow-md">
                <div className="flex items-start justify-between gap-2">
                  <h2 className="font-semibold text-slate-900 group-hover:text-blue-700">{job.title}</h2>
                  {job.location && <span className="shrink-0 text-xs text-slate-500">{job.location}</span>}
                </div>
                <p className="mt-2 line-clamp-2 text-sm text-slate-600">{job.description}</p>
                <div className="mt-3 flex flex-wrap gap-1">
                  {job.effective_skills.slice(0, 6).map((s) => (
                    <span key={s} className="rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-600">{s}</span>
                  ))}
                  {job.effective_skills.length > 6 && <span className="text-xs text-slate-400">+{job.effective_skills.length - 6}</span>}
                </div>
                <dl className="mt-auto grid grid-cols-3 gap-2 border-t border-slate-100 pt-3 text-center">
                  <div><dt className="text-xs text-slate-500">Candidates</dt><dd className="font-semibold tabular-nums">{job.candidate_count}</dd></div>
                  <div><dt className="text-xs text-slate-500">Shortlisted</dt><dd className="font-semibold tabular-nums">{job.shortlisted_count}</dd></div>
                  <div><dt className="text-xs text-slate-500">Avg score</dt><dd className="font-semibold tabular-nums">{job.avg_score == null ? "—" : Math.round(job.avg_score)}</dd></div>
                </dl>
              </Card>
            </Link>
          ))}
        </div>
      )}

      {creating && (
        <Modal title="New job opening" wide onClose={() => setCreating(false)}>
          <JobForm onSubmit={create} onCancel={() => setCreating(false)} submitLabel="Create job" />
        </Modal>
      )}
    </>
  );
}
