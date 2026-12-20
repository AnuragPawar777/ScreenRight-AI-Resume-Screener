import { useState } from "react";
import { EDUCATION_LEVELS } from "../api.js";
import { Button, Field, inputClass } from "./ui.jsx";

const WEIGHT_KEYS = [
  ["skills", "Skills"],
  ["semantic", "Semantic"],
  ["experience", "Experience"],
  ["education", "Education"],
];
const DEFAULT_WEIGHTS = { skills: 40, semantic: 35, experience: 15, education: 10 };

function toForm(job) {
  const w = job?.weights;
  return {
    title: job?.title ?? "",
    description: job?.description ?? "",
    required_skills: (job?.required_skills ?? []).join(", "),
    min_experience_years: job?.min_experience_years ?? "",
    education_level: job?.education_level ?? "",
    location: job?.location ?? "",
    weights: Object.fromEntries(
      WEIGHT_KEYS.map(([k]) => [k, w?.[k] != null ? Math.round(w[k] * 100) : DEFAULT_WEIGHTS[k]]),
    ),
  };
}

export default function JobForm({ job, onSubmit, onCancel, submitLabel = "Save" }) {
  const [form, setForm] = useState(() => toForm(job));
  const [showWeights, setShowWeights] = useState(Boolean(job?.weights));
  const [saving, setSaving] = useState(false);
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));

  async function handleSubmit(e) {
    e.preventDefault();
    setSaving(true);
    try {
      await onSubmit({
        title: form.title.trim(),
        description: form.description.trim(),
        required_skills: form.required_skills.split(",").map((s) => s.trim()).filter(Boolean),
        min_experience_years: form.min_experience_years === "" ? null : Number(form.min_experience_years),
        education_level: form.education_level || null,
        location: form.location.trim() || null,
        weights: showWeights
          ? Object.fromEntries(WEIGHT_KEYS.map(([k]) => [k, Number(form.weights[k]) / 100]))
          : null,
      });
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Job title">
          <input required maxLength={200} className={inputClass} value={form.title} onChange={set("title")} placeholder="Senior Backend Engineer" />
        </Field>
        <Field label="Location">
          <input className={inputClass} value={form.location} onChange={set("location")} placeholder="Remote / Bengaluru" />
        </Field>
      </div>
      <Field label="Job description">
        <textarea required rows={6} className={inputClass} value={form.description} onChange={set("description")} placeholder="Paste the full job description…" />
      </Field>
      <Field label="Required skills" hint="Comma-separated. Leave empty to infer skills from the description.">
        <input className={inputClass} value={form.required_skills} onChange={set("required_skills")} placeholder="Python, FastAPI, PostgreSQL, Docker" />
      </Field>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Minimum experience (years)">
          <input type="number" min={0} max={50} step={0.5} className={inputClass} value={form.min_experience_years} onChange={set("min_experience_years")} placeholder="Not required" />
        </Field>
        <Field label="Minimum education">
          <select className={inputClass} value={form.education_level} onChange={set("education_level")}>
            <option value="">Not required</option>
            {EDUCATION_LEVELS.map((e) => <option key={e.value} value={e.value}>{e.label}</option>)}
          </select>
        </Field>
      </div>

      <div className="rounded-lg border border-slate-200 p-3">
        <label className="flex items-center gap-2 text-sm font-medium text-slate-700">
          <input type="checkbox" checked={showWeights} onChange={(e) => setShowWeights(e.target.checked)} className="rounded border-slate-300" />
          Custom scoring weights
        </label>
        {showWeights && (
          <div className="mt-3 grid gap-3 sm:grid-cols-4">
            {WEIGHT_KEYS.map(([k, label]) => (
              <Field key={k} label={`${label} (${form.weights[k]}%)`}>
                <input
                  type="range" min={0} max={100} step={5} value={form.weights[k]} className="w-full accent-blue-600"
                  onChange={(e) => setForm((f) => ({ ...f, weights: { ...f.weights, [k]: e.target.value } }))}
                />
              </Field>
            ))}
            <p className="text-xs text-slate-500 sm:col-span-4">
              Weights are relative; criteria the job doesn't specify are left out and the rest re-normalised.
            </p>
          </div>
        )}
      </div>

      <div className="flex justify-end gap-2">
        {onCancel && <Button variant="secondary" onClick={onCancel}>Cancel</Button>}
        <Button type="submit" disabled={saving}>{saving ? "Saving…" : submitLabel}</Button>
      </div>
    </form>
  );
}
