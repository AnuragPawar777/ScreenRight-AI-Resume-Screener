import { useState } from "react";

/**
 * Horizontal single-series bar chart with hover tooltips and a table view.
 * Bars are <=24px thick with a 4px rounded data end and square baseline; the
 * value sits at the tip in a text color (never the series color).
 * `colors` may supply a per-row fill (e.g. an ordinal ramp for funnel stages).
 */
export default function BarChart({ title, subtitle, data, labelKey, valueKey = "count", colors, empty = "No data yet", valueLabel = "Count", showShare = true }) {
  const [view, setView] = useState("chart");
  const [hover, setHover] = useState(null);
  const max = Math.max(1, ...data.map((d) => d[valueKey]));
  const total = data.reduce((s, d) => s + d[valueKey], 0);

  return (
    <div className="viz-root rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-4 flex items-start justify-between gap-4">
        <div>
          <h3 className="font-semibold text-slate-900">{title}</h3>
          {subtitle && <p className="text-sm text-slate-500">{subtitle}</p>}
        </div>
        {data.length > 0 && (
          <div className="flex rounded-md border border-slate-200 p-0.5 text-xs" role="tablist">
            {["chart", "table"].map((v) => (
              <button
                key={v} role="tab" aria-selected={view === v} onClick={() => setView(v)}
                className={`rounded px-2 py-1 capitalize ${view === v ? "bg-slate-100 font-medium text-slate-900" : "text-slate-500"}`}
              >{v}</button>
            ))}
          </div>
        )}
      </div>

      {data.length === 0 ? (
        <p className="py-8 text-center text-sm text-slate-400">{empty}</p>
      ) : view === "table" ? (
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-left text-slate-500">
              <th className="py-1.5 font-medium">{labelKey === "skill" ? "Skill" : "Category"}</th>
              <th className="py-1.5 text-right font-medium">{valueLabel}</th>
              {showShare && <th className="py-1.5 text-right font-medium">Share</th>}
            </tr>
          </thead>
          <tbody>
            {data.map((d) => (
              <tr key={d[labelKey]} className="border-b border-slate-100">
                <td className="py-1.5 text-slate-700">{d[labelKey]}</td>
                <td className="py-1.5 text-right tabular-nums text-slate-900">{d[valueKey]}</td>
                {showShare && <td className="py-1.5 text-right tabular-nums text-slate-500">{total ? Math.round((d[valueKey] / total) * 100) : 0}%</td>}
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <ul className="space-y-2.5">
          {data.map((d, i) => {
            const pct = (d[valueKey] / max) * 100;
            const isHover = hover === i;
            return (
              <li
                key={d[labelKey]}
                className="relative grid grid-cols-[7.5rem_1fr] items-center gap-3"
                onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}
              >
                <span className="truncate text-sm text-slate-600" title={d[labelKey]}>{d[labelKey]}</span>
                <div className="flex items-center gap-2 py-1">
                  <div
                    className="h-[18px] rounded-r transition-opacity"
                    style={{
                      width: `${Math.max(pct, d[valueKey] > 0 ? 1.5 : 0)}%`,
                      background: colors?.[i] ?? "var(--viz-series-1)",
                      opacity: hover == null || isHover ? 1 : 0.55,
                    }}
                  />
                  <span className="text-xs tabular-nums text-slate-700">{d[valueKey]}</span>
                </div>
                {isHover && (
                  <div className="pointer-events-none absolute -top-9 left-32 z-10 rounded-md bg-slate-900 px-2.5 py-1.5 text-xs text-white shadow-lg">
                    <span className="font-medium">{d[labelKey]}</span>: {d[valueKey]} {valueLabel.toLowerCase()}
                    {showShare && total > 0 && <span className="text-slate-300"> ({Math.round((d[valueKey] / total) * 100)}%)</span>}
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
