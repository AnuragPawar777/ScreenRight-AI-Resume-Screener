import { ScoreBar, SkillChips } from "./ui.jsx";

const PARTS = [
  ["skill_score", "Skills match"],
  ["semantic_score", "Semantic similarity"],
  ["experience_score", "Experience"],
  ["education_score", "Education"],
];

export default function ScoreBreakdown({ result }) {
  return (
    <div className="space-y-5">
      <section>
        <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Score breakdown</h3>
        <dl className="space-y-2">
          {PARTS.map(([key, label]) => (
            <div key={key} className="grid grid-cols-[9rem_1fr] items-center gap-3">
              <dt className="text-sm text-slate-600">{label}</dt>
              <dd>
                {result[key] == null
                  ? <span className="text-xs text-slate-400">Not required by job</span>
                  : <ScoreBar value={result[key]} label={label} />}
              </dd>
            </div>
          ))}
        </dl>
      </section>
      <section>
        <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Matched skills</h3>
        <SkillChips skills={result.matched_skills} tone="match" />
      </section>
      <section>
        <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Missing skills</h3>
        <SkillChips skills={result.missing_skills} tone="missing" />
      </section>
      <section>
        <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Why this score</h3>
        <ul className="list-disc space-y-1 pl-5 text-sm text-slate-700">
          {result.explanation.map((line) => <li key={line}>{line}</li>)}
        </ul>
      </section>
      {result.skills?.length > 0 && (
        <section>
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">All detected skills</h3>
          <SkillChips skills={result.skills} />
        </section>
      )}
    </div>
  );
}
