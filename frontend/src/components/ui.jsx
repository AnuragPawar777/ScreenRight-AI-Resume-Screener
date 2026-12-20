// Small shared UI primitives.

export function Button({ variant = "primary", className = "", ...props }) {
  const styles = {
    primary: "bg-blue-600 text-white hover:bg-blue-700 disabled:bg-blue-300",
    secondary: "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:text-slate-400",
    danger: "border border-red-200 bg-white text-red-600 hover:bg-red-50 disabled:text-red-300",
    ghost: "text-slate-600 hover:bg-slate-100",
  };
  return (
    <button
      type="button"
      className={`inline-flex items-center justify-center gap-1.5 rounded-md px-3 py-2 text-sm font-medium transition disabled:cursor-not-allowed ${styles[variant]} ${className}`}
      {...props}
    />
  );
}

export function Card({ className = "", children }) {
  return <div className={`rounded-xl border border-slate-200 bg-white shadow-sm ${className}`}>{children}</div>;
}

export function Field({ label, hint, children }) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium text-slate-700">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-slate-500">{hint}</span>}
    </label>
  );
}

export const inputClass =
  "w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm shadow-sm placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20";

export function ErrorBanner({ error, onDismiss }) {
  if (!error) return null;
  return (
    <div role="alert" className="mb-4 flex items-start justify-between gap-4 rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
      <span>{String(error.message || error)}</span>
      {onDismiss && (
        <button onClick={onDismiss} className="font-medium hover:underline">Dismiss</button>
      )}
    </div>
  );
}

export function Spinner({ className = "" }) {
  return (
    <span
      className={`inline-block h-4 w-4 animate-spin rounded-full border-2 border-current border-r-transparent ${className}`}
      aria-label="Loading"
    />
  );
}

export function EmptyState({ title, children }) {
  return (
    <div className="rounded-xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center">
      <p className="font-medium text-slate-700">{title}</p>
      {children && <div className="mt-1 text-sm text-slate-500">{children}</div>}
    </div>
  );
}

const LEVEL_STYLES = {
  Strong: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  Moderate: "bg-amber-50 text-amber-700 ring-amber-600/20",
  Weak: "bg-slate-100 text-slate-600 ring-slate-500/20",
};
const LEVEL_ICONS = { Strong: "▲", Moderate: "●", Weak: "▽" };

export function MatchBadge({ level }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${LEVEL_STYLES[level] || LEVEL_STYLES.Weak}`}>
      <span aria-hidden className="text-[9px]">{LEVEL_ICONS[level]}</span>
      {level}
    </span>
  );
}

const STATUS_STYLES = {
  new: "bg-slate-100 text-slate-700",
  shortlisted: "bg-blue-50 text-blue-700",
  interviewing: "bg-violet-50 text-violet-700",
  hired: "bg-emerald-50 text-emerald-700",
  rejected: "bg-red-50 text-red-700",
};

export function StatusBadge({ status }) {
  return (
    <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium capitalize ${STATUS_STYLES[status]}`}>
      {status}
    </span>
  );
}

export function ScoreBar({ value, label }) {
  const v = value == null ? null : Math.max(0, Math.min(100, value));
  return (
    <div className="flex items-center gap-2">
      <div className="h-1.5 w-full min-w-16 overflow-hidden rounded-full bg-slate-100" role="meter" aria-valuenow={v ?? 0} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
        {v != null && <div className="h-full rounded-full bg-blue-600" style={{ width: `${v}%` }} />}
      </div>
      <span className="w-9 shrink-0 text-right text-sm tabular-nums text-slate-700">
        {v == null ? "—" : Math.round(v)}
      </span>
    </div>
  );
}

export function SkillChips({ skills, tone = "neutral" }) {
  const styles = {
    neutral: "bg-slate-100 text-slate-700",
    match: "bg-emerald-50 text-emerald-700",
    missing: "bg-red-50 text-red-700 line-through decoration-red-300",
  };
  if (!skills?.length) return <span className="text-sm text-slate-400">None</span>;
  return (
    <div className="flex flex-wrap gap-1.5">
      {skills.map((s) => (
        <span key={s} className={`rounded px-2 py-0.5 text-xs font-medium ${styles[tone]}`}>{s}</span>
      ))}
    </div>
  );
}
