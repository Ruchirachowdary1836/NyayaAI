"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { FolderKanban, Plus, Shield, Trash2, Download } from "lucide-react";
import { apiFetch } from "@/lib/api";
import {
  AuraBackground,
  GoldButton,
  JudicialCard,
  ObsidianButton,
} from "@/components/LegalUI";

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
    setStatusMsg("Matter archived to Vault.");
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
    <div className="relative max-w-6xl mx-auto px-4 sm:px-6 py-10 space-y-8">
      <AuraBackground />

      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex flex-wrap items-end justify-between gap-4"
      >
        <div>
          <div className="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.22em] text-gold-600 dark:text-gold-400">
            <FolderKanban className="h-3.5 w-3.5" /> Executive Case Archive
          </div>
          <h1 className="font-serif text-3xl sm:text-5xl font-bold mt-1">
            Matters Vault &amp; <span className="text-gold-gradient">DPDP Rights</span>
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
            Organize active legal matters, verified citations, and exercise DPDP Act 2023 Data Principal rights.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <ObsidianButton onClick={dpdpExport} size="sm">
            <Download className="h-3.5 w-3.5 text-gold-500" /> DPDP Sec 11 Export
          </ObsidianButton>
          <ObsidianButton onClick={dpdpErase} size="sm">
            <Trash2 className="h-3.5 w-3.5 text-rose-500" /> DPDP Sec 12 Erase
          </ObsidianButton>
        </div>
      </motion.div>

      {statusMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/35 text-emerald-700 dark:text-emerald-200 text-xs flex items-center gap-2">
          <Shield className="h-4 w-4 text-emerald-500" /> {statusMsg}
        </div>
      )}

      <JudicialCard hoverLift={false} className="p-6">
        <form onSubmit={addMatter} className="grid sm:grid-cols-2 gap-3.5">
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Matter title (e.g. UPI Fraud FIR & Cyber Complaint)"
            className="px-4 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm focus:outline-none focus:border-gold-400"
          />
          <input
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            placeholder="Practice Area / Category"
            className="px-4 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm focus:outline-none focus:border-gold-400"
          />
          <input
            value={citations}
            onChange={(e) => setCitations(e.target.value)}
            placeholder="Comma-separated statutory citations"
            className="sm:col-span-2 px-4 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-xs font-mono focus:outline-none focus:border-gold-400"
          />
          <textarea
            rows={2}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Case notes, limitation dates, and procedural next steps..."
            className="sm:col-span-2 px-4 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm focus:outline-none focus:border-gold-400"
          />
          <div className="sm:col-span-2">
            <GoldButton type="submit" size="md" className="w-full">
              <Plus className="h-4 w-4" /> Archive Matter
            </GoldButton>
          </div>
        </form>
      </JudicialCard>

      <div className="grid md:grid-cols-2 gap-5">
        {matters.map((m, idx) => (
          <JudicialCard key={m.matter_id} delay={idx * 0.05} className="p-6 space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h3 className="font-serif text-xl font-bold">{m.title}</h3>
              <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-gold-500/15 text-gold-700 dark:text-gold-300 border border-gold-500/30 font-semibold">
                {m.category}
              </span>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-300 whitespace-pre-wrap leading-relaxed">
              {m.notes}
            </p>
            <div className="flex flex-wrap gap-1.5 pt-1">
              {(m.citations || []).map((c, i) => (
                <span
                  key={i}
                  className="text-[11px] px-2.5 py-0.5 rounded-lg bg-white/70 dark:bg-[#080b13] border border-gold-500/25 font-mono text-gold-700 dark:text-gold-300"
                >
                  {c}
                </span>
              ))}
            </div>
          </JudicialCard>
        ))}
      </div>
    </div>
  );
}
