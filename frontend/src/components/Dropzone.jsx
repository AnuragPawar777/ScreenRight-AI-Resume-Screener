import { useRef, useState } from "react";
import { Spinner } from "./ui.jsx";

const ACCEPT = ".pdf,.docx,.txt";

export default function Dropzone({ onFiles, busy, multiple = true, label }) {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);

  function handle(files) {
    if (files?.length && !busy) onFiles(multiple ? [...files] : [files[0]]);
  }

  return (
    <div
      role="button"
      tabIndex={0}
      onClick={() => !busy && inputRef.current?.click()}
      onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && inputRef.current?.click()}
      onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => { e.preventDefault(); setDragging(false); handle(e.dataTransfer.files); }}
      className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-8 text-center transition ${
        dragging ? "border-blue-500 bg-blue-50" : "border-slate-300 bg-white hover:border-blue-400 hover:bg-slate-50"
      } ${busy ? "cursor-wait opacity-70" : ""}`}
    >
      <input
        ref={inputRef} type="file" accept={ACCEPT} multiple={multiple} className="hidden"
        onChange={(e) => { handle(e.target.files); e.target.value = ""; }}
      />
      {busy ? (
        <span className="flex items-center gap-2 text-sm text-slate-600"><Spinner /> Analysing resumes…</span>
      ) : (
        <>
          <svg className="mb-2 h-8 w-8 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5M16.5 7.5L12 3m0 0L7.5 7.5M12 3v13.5" />
          </svg>
          <p className="text-sm font-medium text-slate-700">{label || "Drop resumes here or click to browse"}</p>
          <p className="mt-1 text-xs text-slate-500">PDF, DOCX or TXT · up to 10 MB each{multiple ? " · up to 50 at once" : ""}</p>
        </>
      )}
    </div>
  );
}
