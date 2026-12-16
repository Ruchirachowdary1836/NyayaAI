"use client";

import { useEffect, useState } from "react";
import { ArrowLeftRight, Search } from "lucide-react";
import { apiFetch, LawMapping } from "@/lib/api";

export default function LawConverterPage() {
  const [act, setAct] = useState("IPC");
  const [section, setSection] = useState("420");
  const [searchQuery, setSearchQuery] = useState("");
  const [mappings, setMappings] = useState<LawMapping[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function convertExact() {
    setLoading(true);
    setError("");
    try {
      const res = await apiFetch<{ mappings: LawMapping[] }>(
        `/api/v1/kg/convert?act=${encodeURIComponent(act)}&section=${encodeURIComponent(section)}`
      );
      setMappings(res.mappings);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Conversion failed");
    } finally {
      setLoading(false);
    }
  }

  async function searchAll(q: string) {
    setLoading(true);
    setError("");
    try {
      const res = await apiFetch<{ mappings: LawMapping[] }>(
        `/api/v1/kg/search?q=${encodeURIComponent(q)}`
      );
      setMappings(res.mappings);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    searchAll("");
  }, []);

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold flex items-center gap-2">
        <ArrowLeftRight className="h-5 w-5 text-amber-500" /> Indian Criminal Law Converter (2023 Reforms)
      </h1>
      <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
        Bidirectional lookup across IPC 1860 ↔ BNS 2023, CrPC 1973 ↔ BNSS 2023, and Indian Evidence Act 1872 ↔ BSA 2023.
      </p>

      {/* Exact Converter */}
      <div className="mt-6 p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50 grid sm:grid-cols-4 gap-3">
        <select
          value={act}
          onChange={(e) => setAct(e.target.value)}
          className="px-3 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
        >
          <option value="IPC">IPC (1860) → BNS</option>
          <option value="BNS">BNS (2023) → IPC</option>
          <option value="CrPC">CrPC (1973) → BNSS</option>
          <option value="BNSS">BNSS (2023) → CrPC</option>
          <option value="IEA">Evidence Act (1872) → BSA</option>
          <option value="BSA">BSA (2023) → Evidence Act</option>
        </select>
        <input
          value={section}
          onChange={(e) => setSection(e.target.value)}
          placeholder="Section (e.g. 302, 420, 498A, 154, 65B)"
          className="sm:col-span-2 px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
        />
        <button
          onClick={convertExact}
          disabled={loading}
          className="px-4 py-2.5 rounded-xl bg-amber-600 hover:bg-amber-700 text-white font-semibold text-sm"
        >
          Convert Section
        </button>
      </div>

      {/* Free-text Search */}
      <div className="mt-4 flex gap-2">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            value={searchQuery}
            onChange={(e) => {
              setSearchQuery(e.target.value);
              searchAll(e.target.value);
            }}
            placeholder="Filter by offence or topic (e.g. murder, FIR, electronic evidence, anticipatory bail, snatching)..."
            className="w-full pl-10 pr-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
          />
        </div>
      </div>

      {error && (
        <div className="mt-4 p-3 rounded-xl bg-rose-50 dark:bg-rose-950 text-rose-600 dark:text-rose-200 text-sm">
          {error}
        </div>
      )}

      {/* Results Grid */}
      <div className="mt-6 grid md:grid-cols-2 gap-4">
        {mappings.map((m, idx) => (
          <div
            key={`${m.old_act}-${m.old_section}-${m.new_section}-${idx}`}
            className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/60 space-y-2"
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-sm font-bold">
                <span className="px-2.5 py-0.5 rounded-md bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                  {m.old_act} {m.old_section}
                </span>
                <span className="text-slate-400">→</span>
                <span className="px-2.5 py-0.5 rounded-md bg-amber-100 dark:bg-amber-950 text-amber-800 dark:text-amber-300 border border-amber-300/60 dark:border-amber-800">
                  {m.new_act} {m.new_section}
                </span>
              </div>
              <span className="text-[11px] text-slate-400">Eff. {m.effective_date}</span>
            </div>
            <h3 className="font-semibold text-base">{m.subject}</h3>
            <p className="text-xs text-slate-600 dark:text-slate-300">{m.summary}</p>
            <div className="text-xs p-2.5 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-200 border border-emerald-200 dark:border-emerald-900">
              <strong>Key Change:</strong> {m.key_changes}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
