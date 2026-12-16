"use client";

import { useEffect, useState } from "react";
import { FolderKanban, Plus, Shield, Trash2, Download } from "lucide-react";
import { apiFetch } from "@/lib/api";

interface Matter {
  matter_id: string;
  title: string;
  category: string;
  notes: string;
  citations: string[];
  created_at: string;
}

export default function SavedMattersPage() {
  const [matters, setMatters] = useState<Matter[]>([]);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("Criminal Law (BNS/BNSS)");
  const [notes, setNotes] = useState("");
  const [citations, setCitations] = useState("Section 318(4) BNS, Section 173 BNSS");
  const [statusMsg, setStatusMsg] = useState("");

  async function loadMatters() {
    try {
      const res = await apiFetch<{ matters: Matter[] }>("/api/v1/matters");
      setMatters(res.matters);
    } catch {
      // ignore if API offline
    }
  }

  useEffect(() => {
    loadMatters();
  }, []);

  async function addMatter(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim()) return;
    await apiFetch("/api/v1/matters", {
      method: "POST",
      body: JSON.stringify({
        title,
        category,
        notes,
        citations: citations.split(",").map((c) => c.trim()).filter(Boolean),
      }),
    });
    setTitle("");
    setNotes("");
    setStatusMsg("Matter saved.");
    loadMatters();
  }

  async function dpdpExport() {
    const data = await apiFetch<Record<string, unknown>>("/api/v1/dpdp/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "nyayaai_dpdp_section11_export.json";
    a.click();
    URL.revokeObjectURL(url);
    setStatusMsg("Exported personal data per DPDP Act 2023 Section 11.");
  }

  async function dpdpErase() {
    await apiFetch("/api/v1/dpdp/erase", { method: "DELETE" });
    setStatusMsg("Erased personal sessions & matters per DPDP Act 2023 Section 12.");
    loadMatters();
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <FolderKanban className="h-5 w-5 text-amber-500" /> Saved Matters &amp; DPDP Controls
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Organize active legal matters, verified citations, and exercise your DPDP Act 2023 Data Principal rights.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={dpdpExport}
            className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-xs font-semibold inline-flex items-center gap-1.5"
          >
            <Download className="h-3.5 w-3.5" /> DPDP Sec 11 Export
          </button>
          <button
            onClick={dpdpErase}
            className="px-3 py-2 rounded-xl border border-rose-400/50 text-rose-500 text-xs font-semibold inline-flex items-center gap-1.5"
          >
            <Trash2 className="h-3.5 w-3.5" /> DPDP Sec 12 Erase
          </button>
        </div>
      </div>

      {statusMsg && (
        <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-300 dark:border-emerald-800 text-emerald-700 dark:text-emerald-200 text-xs flex items-center gap-2">
          <Shield className="h-4 w-4" /> {statusMsg}
        </div>
      )}

      <form
        onSubmit={addMatter}
        className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50 grid sm:grid-cols-2 gap-3"
      >
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Matter title (e.g. UPI Fraud FIR & Cyber Complaint)"
          className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
        />
        <input
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          placeholder="Category"
          className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
        />
        <input
          value={citations}
          onChange={(e) => setCitations(e.target.value)}
          placeholder="Comma-separated citations"
          className="sm:col-span-2 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
        />
        <textarea
          rows={2}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Case notes and next procedural steps..."
          className="sm:col-span-2 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
        />
        <button
          type="submit"
          className="sm:col-span-2 py-2.5 rounded-xl bg-amber-600 hover:bg-amber-700 text-white font-semibold text-sm inline-flex items-center justify-center gap-2"
        >
          <Plus className="h-4 w-4" /> Save Matter
        </button>
      </form>

      <div className="grid md:grid-cols-2 gap-4">
        {matters.map((m) => (
          <div key={m.matter_id} className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/60 space-y-2">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-base">{m.title}</h3>
              <span className="text-[11px] px-2 py-0.5 rounded-full bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300">
                {m.category}
              </span>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-300 whitespace-pre-wrap">{m.notes}</p>
            <div className="flex flex-wrap gap-1.5 pt-1">
              {(m.citations || []).map((c, i) => (
                <span key={i} className="text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 font-mono">
                  {c}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
