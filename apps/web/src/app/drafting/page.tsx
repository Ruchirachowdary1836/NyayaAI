"use client";

import { useState } from "react";
import { FileText, Download, Sparkles } from "lucide-react";
import { API_BASE, apiFetch, authHeaders } from "@/lib/api";

const TEMPLATES = [
  { id: "fir", label: "FIR Draft (Section 173 BNSS)" },
  { id: "legal_notice", label: "Formal Legal Notice" },
  { id: "plaint", label: "Civil Plaint (Order VII CPC)" },
  { id: "writ_petition", label: "Writ Petition (Article 226 / 32)" },
  { id: "compliance_memo", label: "Contract & DPDP Compliance Memo" },
];

export default function DraftingStudioPage() {
  const [templateType, setTemplateType] = useState("fir");
  const [complainant, setComplainant] = useState("Ramesh Kumar");
  const [respondent, setRespondent] = useState("XYZ FinTech Pvt. Ltd.");
  const [jurisdiction, setJurisdiction] = useState("Cyber Crime Police Station, Hyderabad");
  const [sections, setSections] = useState("Section 318(4) BNS, 2023; Section 66D IT Act, 2000; Section 173 BNSS, 2023");
  const [facts, setFacts] = useState(
    "On 12 October 2025, the Respondent fraudulently induced the Informant via a spoofed UPI link to transfer Rs. 1,25,000."
  );
  const [relief, setRelief] = useState("Register FIR under Section 173 BNSS, freeze recipient bank accounts, and investigate.");

  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function generateDraft() {
    setLoading(true);
    setError("");
    try {
      const res = await apiFetch<{ title: string; content: string }>("/api/v1/drafts/generate", {
        method: "POST",
        body: JSON.stringify({
          template_type: templateType,
          fields: { complainant, respondent, jurisdiction, sections, facts, relief },
        }),
      });
      setTitle(res.title);
      setContent(res.content);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Draft generation failed");
    } finally {
      setLoading(false);
    }
  }

  async function exportFile(format: "docx" | "pdf") {
    if (!content.trim()) return;
    setError("");
    try {
      const res = await fetch(`${API_BASE}/api/v1/drafts/export`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ title: title || "NyayaAI Legal Draft", content, format }),
      });
      if (!res.ok) throw new Error(`Export failed (${res.status})`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${(title || "nyayaai_draft").replace(/[^a-z0-9]/gi, "_").slice(0, 48)}.${format}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed");
    }
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold flex items-center gap-2">
        <FileText className="h-5 w-5 text-amber-500" /> Document Drafting Studio
      </h1>
      <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
        Generate BNS/BNSS/DPDP-aware Indian legal drafts, edit inline, and export directly to DOCX or PDF.
      </p>

      <div className="mt-6 grid lg:grid-cols-2 gap-6">
        {/* Form */}
        <div className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50 space-y-4">
          <div>
            <label className="block text-xs font-semibold mb-1">Document Template</label>
            <select
              value={templateType}
              onChange={(e) => setTemplateType(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            >
              {TEMPLATES.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>

          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Complainant / Petitioner</label>
              <input
                value={complainant}
                onChange={(e) => setComplainant(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Accused / Respondent</label>
              <input
                value={respondent}
                onChange={(e) => setRespondent(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Court / Police Station / Jurisdiction</label>
            <input
              value={jurisdiction}
              onChange={(e) => setJurisdiction(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Applicable Statutory Sections</label>
            <input
              value={sections}
              onChange={(e) => setSections(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Facts Summary</label>
            <textarea
              rows={3}
              value={facts}
              onChange={(e) => setFacts(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Prayer / Relief Sought</label>
            <textarea
              rows={2}
              value={relief}
              onChange={(e) => setRelief(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 text-sm"
            />
          </div>

          <button
            onClick={generateDraft}
            disabled={loading}
            className="w-full py-2.5 rounded-xl bg-amber-600 hover:bg-amber-700 text-white font-semibold text-sm inline-flex items-center justify-center gap-2"
          >
            <Sparkles className="h-4 w-4" /> {loading ? "Generating..." : "Generate Legal Draft"}
          </button>

          {error && <p className="text-xs text-rose-500">{error}</p>}
        </div>

        {/* Live Editor & Export */}
        <div className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/60 flex flex-col">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Draft title..."
              className="flex-1 font-semibold text-sm px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-transparent"
            />
            <div className="flex gap-2">
              <button
                onClick={() => exportFile("docx")}
                disabled={!content}
                className="px-3 py-1.5 rounded-lg bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 text-xs font-semibold inline-flex items-center gap-1 disabled:opacity-40"
              >
                <Download className="h-3.5 w-3.5" /> DOCX
              </button>
              <button
                onClick={() => exportFile("pdf")}
                disabled={!content}
                className="px-3 py-1.5 rounded-lg bg-amber-600 text-white text-xs font-semibold inline-flex items-center gap-1 disabled:opacity-40"
              >
                <Download className="h-3.5 w-3.5" /> PDF
              </button>
            </div>
          </div>

          <textarea
            rows={20}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Click 'Generate Legal Draft' to populate the editor, then customize and export as DOCX or PDF..."
            className="flex-1 w-full p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 font-mono text-xs leading-relaxed"
          />
        </div>
      </div>
    </div>
  );
}
