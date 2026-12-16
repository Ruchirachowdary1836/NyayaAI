"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { FileText, Download, Sparkles } from "lucide-react";
import { API_BASE, apiFetch, authHeaders } from "@/lib/api";
import {
  AuraBackground,
  GoldButton,
  JudicialCard,
  ObsidianButton,
} from "@/components/LegalUI";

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
  const [sections, setSections] = useState(
    "Section 318(4) BNS, 2023; Section 66D IT Act, 2000; Section 173 BNSS, 2023"
  );
  const [facts, setFacts] = useState(
    "On 12 October 2025, the Respondent fraudulently induced the Informant via a spoofed UPI link to transfer Rs. 1,25,000."
  );
  const [relief, setRelief] = useState(
    "Register FIR under Section 173 BNSS, freeze recipient bank accounts, and initiate investigation."
  );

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
    <div className="relative max-w-7xl mx-auto px-4 sm:px-6 py-10">
      <AuraBackground />

      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
        <div className="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.22em] text-gold-600 dark:text-gold-400">
          <FileText className="h-3.5 w-3.5" /> Chambers Drafting Desk
        </div>
        <h1 className="font-serif text-3xl sm:text-5xl font-bold mt-1">
          Document Drafting <span className="text-gold-gradient">Studio</span>
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-2">
          Draft court-structured Indian pleadings &amp; compliance memos, refine inline, and export directly to DOCX or PDF.
        </p>
      </motion.div>

      <div className="mt-8 grid lg:grid-cols-2 gap-6">
        <JudicialCard hoverLift={false} className="p-6 space-y-4">
          <div>
            <label className="block text-[11px] uppercase tracking-wider font-semibold text-gold-600 dark:text-gold-400 mb-1.5">
              Legal Instrument Template
            </label>
            <select
              value={templateType}
              onChange={(e) => setTemplateType(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl judicial-glass bg-white/90 dark:bg-[#0b0f19] text-sm focus:outline-none focus:border-gold-400"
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
              <label className="block text-[11px] uppercase tracking-wider font-semibold text-slate-500 mb-1">
                Complainant / Petitioner
              </label>
              <input
                value={complainant}
                onChange={(e) => setComplainant(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm"
              />
            </div>
            <div>
              <label className="block text-[11px] uppercase tracking-wider font-semibold text-slate-500 mb-1">
                Accused / Respondent
              </label>
              <input
                value={respondent}
                onChange={(e) => setRespondent(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-[11px] uppercase tracking-wider font-semibold text-slate-500 mb-1">
              Court / Police Station / Jurisdiction
            </label>
            <input
              value={jurisdiction}
              onChange={(e) => setJurisdiction(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm"
            />
          </div>

          <div>
            <label className="block text-[11px] uppercase tracking-wider font-semibold text-slate-500 mb-1">
              Applicable Statutory Provisions
            </label>
            <input
              value={sections}
              onChange={(e) => setSections(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm font-mono text-xs"
            />
          </div>

          <div>
            <label className="block text-[11px] uppercase tracking-wider font-semibold text-slate-500 mb-1">
              Chronological Facts
            </label>
            <textarea
              rows={3}
              value={facts}
              onChange={(e) => setFacts(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm"
            />
          </div>

          <div>
            <label className="block text-[11px] uppercase tracking-wider font-semibold text-slate-500 mb-1">
              Prayer / Relief Sought
            </label>
            <textarea
              rows={2}
              value={relief}
              onChange={(e) => setRelief(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm"
            />
          </div>

          <GoldButton onClick={generateDraft} disabled={loading} size="lg" className="w-full">
            <Sparkles className="h-4 w-4" /> {loading ? "Drafting Pleading..." : "Generate Legal Draft"}
          </GoldButton>

          {error && <p className="text-xs text-rose-500">{error}</p>}
        </JudicialCard>

        {/* Live Parchment / Chambers Editor */}
        <JudicialCard hoverLift={false} className="p-6 flex flex-col">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Document heading..."
              className="flex-1 font-serif font-bold text-base px-3 py-2 rounded-xl judicial-glass bg-transparent"
            />
            <div className="flex gap-2">
              <ObsidianButton onClick={() => exportFile("docx")} disabled={!content} size="sm">
                <Download className="h-3.5 w-3.5 text-gold-500" /> DOCX
              </ObsidianButton>
              <GoldButton onClick={() => exportFile("pdf")} disabled={!content} size="sm">
                <Download className="h-3.5 w-3.5" /> PDF
              </GoldButton>
            </div>
          </div>

          <textarea
            rows={22}
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Click 'Generate Legal Draft' to compose a structured pleading, edit directly, and export as DOCX or PDF..."
            className="flex-1 w-full p-5 rounded-xl bg-[#fdfbf6] dark:bg-[#070a12] border border-gold-500/25 font-mono text-xs leading-relaxed text-slate-800 dark:text-slate-100 focus:outline-none focus:border-gold-400"
          />
        </JudicialCard>
      </div>
    </div>
  );
}
