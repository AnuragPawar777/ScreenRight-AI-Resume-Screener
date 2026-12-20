import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, educationLabel, STATUSES } from "../api.js";
import CandidatePanel from "../components/CandidatePanel.jsx";
import Dropzone from "../components/Dropzone.jsx";
import JobForm from "../components/JobForm.jsx";
import Modal from "../components/Modal.jsx";
import {
  Button, Card, EmptyState, ErrorBanner, MatchBadge, ScoreBar, Spinner, StatusBadge, inputClass,
} from "../components/ui.jsx";

const SORTS = { score: "Score", name: "Name", experience: "Experience", created_at: "Uploaded" };

function useDebounced(value, ms = 300) {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}

export default function JobDetailPage() {
  const { jobId } = useParams();
  const navigate = useNavigate();
  const [job, setJob] = useState(null);
  const [candidates, setCandidates] = useState(null);
  const [error, setError] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadReport, setUploadReport] = useState(null);
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [selected, setSelected] = useState(new Set());
  const [openId, setOpenId] = useState(null);

  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [matchLevel, setMatchLevel] = useState("");
  const [skills, setSkills] = useState("");
  const [minScore, setMinScore] = useState(0);
  const [sort, setSort] = useState("-score");
  const debouncedSearch = useDebounced(search);
  const debouncedSkills = useDebounced(skills);

  const filters = useMemo(() => ({
    search: debouncedSearch.trim(),
    status,
    match_level: matchLevel,
    skills: debouncedSkills.trim(),
    min_score: minScore > 0 ? minScore : undefined,
    sort,
  }), [debouncedSearch, status, matchLevel, debouncedSkills, minScore, sort]);

  const loadJob = useCallback(() => api.getJob(jobId).then(setJob).catch(setError), [jobId]);
  const loadCandidates = useCallback(
    () => api.listCandidates(jobId, filters).then((c) => {
      setCandidates(c);
      setSelected((prev) => new Set([...prev].filter((id) => c.some((x) => x.id === id))));
    }).catch(setError),
    [jobId, filters],
  );
  const refresh = useCallback(() => { loadJob(); loadCandidates(); }, [loadJob, loadCandidates]);

  useEffect(() => { loadJob(); }, [loadJob]);
  useEffect(() => { loadCandidates(); }, [loadCandidates]);

  async function upload(files) {
    setUploading(true);
    setUploadReport(null);
    try {
      const res = await api.uploadResumes(jobId, files);
      setUploadReport(res);
      refresh();
    } catch (e) {
      setError(e);
    } finally {
      setUploading(false);
    }
  }

  async function run(action) {
    setBusy(true);
    try { await action(); refresh(); } catch (e) { setError(e); } finally { setBusy(false); }
  }

  const bulkStatus = (s) => run(async () => { await api.bulkStatus([...selected], s); setSelected(new Set()); });
  const bulkDelete = () => {
    if (!confirm(`Delete ${selected.size} candidate(s) and their resume files?`)) return;
    run(async () => { await api.bulkDelete([...selected]); setSelected(new Set()); });
  };

  async function saveJob(payload) {
    try {
      const updated = await api.updateJob(jobId, payload);
      setJob(updated);
      setEditing(false);
      loadCandidates();
    } catch (e) {
      setError(e);
    }
  }

  async function deleteJob() {
    if (!confirm("Delete this job, all its candidates and their resume files?")) return;
    try { await api.deleteJob(jobId); navigate("/"); } catch (e) { setError(e); }
  }

  function toggleSort(key) {
    setSort((s) => (s === `-${key}` ? key : `-${key}`));
  }

  const exportParams = { ...filters, ids: selected.size ? [...selected].join(",") : undefined };
  const allSelected = candidates?.length > 0 && candidates.every((c) => selected.has(c.id));

  if (!job) {
    return error
      ? <><ErrorBanner error={error} /><Link to="/" className="text-sm text-blue-700 hover:underline">← Back to jobs</Link></>
      : <div className="flex justify-center py-16 text-slate-500"><Spinner /></div>;
  }

  return (
    <>
      <Link to="/" className="text-sm text-slate-500 hover:text-slate-800">← All jobs</Link>
      <div className="mb-6 mt-2 flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{job.title}</h1>
          <p className="mt-1 text-sm text-slate-500">
            {[job.location,
              job.min_experience_years != null && `${job.min_experience_years}+ yrs`,
              job.education_level && educationLabel(job.education_level),
            ].filter(Boolean).join(" · ") || "No experience or education requirement"}
          </p>
          <div className="mt-2 flex flex-wrap gap-1">
            {job.effective_skills.map((s) => <span key={s} className="rounded bg-blue-50 px-2 py-0.5 text-xs font-medium text-blue-700">{s}</span>)}
            {!job.required_skills.length && job.effective_skills.length > 0 && (
              <span className="text-xs text-slate-400">(inferred from description)</span>
            )}
          </div>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" disabled={busy} onClick={() => run(() => api.rescoreJob(jobId))}>Re-score</Button>
          <Button variant="secondary" onClick={() => setEditing(true)}>Edit job</Button>
          <Button variant="danger" onClick={deleteJob}>Delete</Button>
        </div>
      </div>

      <ErrorBanner error={error} onDismiss={() => setError(null)} />

      <div className="mb-6 grid gap-4 lg:grid-cols-[2fr_1fr]">
        <Dropzone onFiles={upload} busy={uploading} />
        <Card className="grid grid-cols-3 content-center gap-2 p-5 text-center">
          <div><p className="text-xs text-slate-500">Candidates</p><p className="text-2xl font-semibold tabular-nums">{job.candidate_count}</p></div>
          <div><p className="text-xs text-slate-500">Shortlisted</p><p className="text-2xl font-semibold tabular-nums">{job.shortlisted_count}</p></div>
          <div><p className="text-xs text-slate-500">Avg score</p><p className="text-2xl font-semibold tabular-nums">{job.avg_score == null ? "—" : Math.round(job.avg_score)}</p></div>
        </Card>
      </div>

      {uploadReport && (
        <div className="mb-6 rounded-md border border-slate-200 bg-white px-4 py-3 text-sm">
          <div className="flex justify-between">
            <span><strong>{uploadReport.created.length}</strong> resume(s) analysed{uploadReport.errors.length > 0 && <>, <strong className="text-red-600">{uploadReport.errors.length}</strong> skipped</>}.</span>
            <button className="text-slate-500 hover:underline" onClick={() => setUploadReport(null)}>Dismiss</button>
          </div>
          {uploadReport.errors.length > 0 && (
            <ul className="mt-2 list-disc pl-5 text-red-700">
              {uploadReport.errors.map((e, i) => <li key={i}><span className="font-medium">{e.filename}</span>: {e.error}</li>)}
            </ul>
          )}
        </div>
      )}

      <Card>
        <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 p-4">
          <input className={`${inputClass} max-w-56`} placeholder="Search name, email, text…" value={search} onChange={(e) => setSearch(e.target.value)} />
          <input className={`${inputClass} max-w-48`} placeholder="Has skills: aws, docker" value={skills} onChange={(e) => setSkills(e.target.value)} />
          <select className={`${inputClass} w-36`} value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Status">
            <option value="">All statuses</option>
            {STATUSES.map((s) => <option key={s} value={s} className="capitalize">{s}</option>)}
          </select>
          <select className={`${inputClass} w-36`} value={matchLevel} onChange={(e) => setMatchLevel(e.target.value)} aria-label="Match level">
            <option value="">All matches</option>
            {["Strong", "Moderate", "Weak"].map((l) => <option key={l}>{l}</option>)}
          </select>
          <label className="flex items-center gap-2 text-sm text-slate-600">
            Min score
            <input type="range" min={0} max={100} step={5} value={minScore} onChange={(e) => setMinScore(Number(e.target.value))} className="w-24 accent-blue-600" />
            <span className="w-6 tabular-nums">{minScore}</span>
          </label>
          <div className="ml-auto">
            <a href={api.exportUrl(jobId, exportParams)} className="inline-flex items-center rounded-md border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">
              Export CSV{selected.size ? ` (${selected.size})` : ""}
            </a>
          </div>
        </div>

        {selected.size > 0 && (
          <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 bg-blue-50/60 px-4 py-2 text-sm">
            <span className="font-medium text-slate-700">{selected.size} selected</span>
            <Button variant="secondary" disabled={busy} onClick={() => bulkStatus("shortlisted")}>Shortlist</Button>
            <Button variant="secondary" disabled={busy} onClick={() => bulkStatus("interviewing")}>Interview</Button>
            <Button variant="secondary" disabled={busy} onClick={() => bulkStatus("rejected")}>Reject</Button>
            <Button variant="danger" disabled={busy} onClick={bulkDelete}>Delete</Button>
            <Button variant="ghost" onClick={() => setSelected(new Set())}>Clear</Button>
          </div>
        )}

        {candidates === null ? (
          <div className="flex justify-center py-12 text-slate-500"><Spinner /></div>
        ) : candidates.length === 0 ? (
          <div className="p-6">
            <EmptyState title={job.candidate_count ? "No candidates match these filters" : "No resumes yet"}>
              {job.candidate_count ? "Try loosening the filters." : "Upload resumes above to rank candidates against this job."}
            </EmptyState>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="w-10 px-4 py-3">
                    <input type="checkbox" aria-label="Select all" checked={allSelected}
                      onChange={() => setSelected(allSelected ? new Set() : new Set(candidates.map((c) => c.id)))} />
                  </th>
                  <th className="w-10 px-2 py-3">#</th>
                  {[["name", "Candidate"], ["score", "Score"]].map(([key, label]) => (
                    <th key={key} className="px-3 py-3">
                      <button className="inline-flex items-center gap-1 font-semibold uppercase hover:text-slate-800" onClick={() => toggleSort(key)}>
                        {label}{sort.replace("-", "") === key && <span>{sort.startsWith("-") ? "↓" : "↑"}</span>}
                      </button>
                    </th>
                  ))}
                  <th className="px-3 py-3">Match</th>
                  <th className="px-3 py-3">Skills</th>
                  <th className="px-3 py-3">
                    <button className="inline-flex items-center gap-1 font-semibold uppercase hover:text-slate-800" onClick={() => toggleSort("experience")}>
                      Exp.{sort.replace("-", "") === "experience" && <span>{sort.startsWith("-") ? "↓" : "↑"}</span>}
                    </button>
                  </th>
                  <th className="px-3 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {candidates.map((c, i) => (
                  <tr key={c.id} className="cursor-pointer hover:bg-slate-50" onClick={() => setOpenId(c.id)}>
                    <td className="px-4 py-3" onClick={(e) => e.stopPropagation()}>
                      <input type="checkbox" aria-label={`Select ${c.name || c.filename}`} checked={selected.has(c.id)}
                        onChange={() => setSelected((s) => { const n = new Set(s); n.has(c.id) ? n.delete(c.id) : n.add(c.id); return n; })} />
                    </td>
                    <td className="px-2 py-3 tabular-nums text-slate-400">{i + 1}</td>
                    <td className="max-w-64 px-3 py-3">
                      <p className="truncate font-medium text-slate-900">{c.name || "Unknown name"}</p>
                      <p className="truncate text-xs text-slate-500">{c.email || c.filename}</p>
                    </td>
                    <td className="w-44 px-3 py-3"><ScoreBar value={c.score} label="Overall score" /></td>
                    <td className="px-3 py-3"><MatchBadge level={c.match_level} /></td>
                    <td className="px-3 py-3 tabular-nums text-slate-700">
                      {c.skill_score == null ? "—" : `${c.matched_skills.length}/${c.matched_skills.length + c.missing_skills.length}`}
                    </td>
                    <td className="px-3 py-3 tabular-nums text-slate-700">{c.experience_years == null ? "—" : `${c.experience_years}y`}</td>
                    <td className="px-3 py-3"><StatusBadge status={c.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {editing && (
        <Modal title="Edit job" wide onClose={() => setEditing(false)}>
          <p className="mb-4 rounded-md bg-amber-50 px-3 py-2 text-xs text-amber-800">
            Changing the description or requirements re-scores every candidate for this job.
          </p>
          <JobForm job={job} onSubmit={saveJob} onCancel={() => setEditing(false)} />
        </Modal>
      )}
      {openId != null && (
        <CandidatePanel candidateId={openId} onClose={() => setOpenId(null)} onChanged={refresh} />
      )}
    </>
  );
}
