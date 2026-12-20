const BASE = (import.meta.env.VITE_API_URL || "/api").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

function formatDetail(detail) {
  if (!detail) return null;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d) => `${(d.loc || []).filter((p) => p !== "body").join(".")}: ${d.msg}`)
      .join("; ");
  }
  return JSON.stringify(detail);
}

async function request(path, { method = "GET", body, form, params } = {}) {
  const url = new URL(BASE + path, window.location.origin);
  Object.entries(params || {}).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") url.searchParams.set(k, v);
  });
  const init = { method, headers: {} };
  if (form) init.body = form;
  else if (body !== undefined) {
    init.headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }

  let res;
  try {
    res = await fetch(url, init);
  } catch {
    throw new ApiError("Cannot reach the server. Is the backend running?", 0);
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    throw new ApiError(formatDetail(data?.detail) || `Request failed (${res.status})`, res.status);
  }
  return data;
}

export const api = {
  health: () => request("/health"),

  listJobs: () => request("/jobs"),
  getJob: (id) => request(`/jobs/${id}`),
  createJob: (job) => request("/jobs", { method: "POST", body: job }),
  updateJob: (id, job) => request(`/jobs/${id}`, { method: "PATCH", body: job }),
  deleteJob: (id) => request(`/jobs/${id}`, { method: "DELETE" }),
  rescoreJob: (id) => request(`/jobs/${id}/rescore`, { method: "POST" }),

  uploadResumes: (jobId, files) => {
    const form = new FormData();
    [...files].forEach((f) => form.append("files", f));
    return request(`/jobs/${jobId}/resumes`, { method: "POST", form });
  },

  listCandidates: (jobId, params) => request(`/jobs/${jobId}/candidates`, { params }),
  exportUrl: (jobId, params) => {
    const url = new URL(`${BASE}/jobs/${jobId}/candidates/export`, window.location.origin);
    Object.entries(params || {}).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") url.searchParams.set(k, v);
    });
    return url.toString();
  },
  getCandidate: (id) => request(`/candidates/${id}`),
  resumeUrl: (id) => `${BASE}/candidates/${id}/resume`,
  updateCandidate: (id, patch) => request(`/candidates/${id}`, { method: "PATCH", body: patch }),
  deleteCandidate: (id) => request(`/candidates/${id}`, { method: "DELETE" }),
  bulkStatus: (ids, status) =>
    request("/candidates/bulk-status", { method: "POST", body: { ids, status } }),
  bulkDelete: (ids) => request("/candidates/bulk-delete", { method: "POST", body: { ids } }),

  analytics: (jobId) => request("/analytics", { params: { job_id: jobId } }),

  quickScore: (file, fields) => {
    const form = new FormData();
    form.append("file", file);
    Object.entries(fields).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") form.append(k, v);
    });
    return request("/score", { method: "POST", form });
  },
};

export const STATUSES = ["new", "shortlisted", "interviewing", "hired", "rejected"];
export const EDUCATION_LEVELS = [
  { value: "high_school", label: "High school" },
  { value: "diploma", label: "Diploma / Associate" },
  { value: "bachelor", label: "Bachelor's" },
  { value: "master", label: "Master's" },
  { value: "phd", label: "PhD" },
];
export const educationLabel = (v) => EDUCATION_LEVELS.find((e) => e.value === v)?.label ?? "—";
