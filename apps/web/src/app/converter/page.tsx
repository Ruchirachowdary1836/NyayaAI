"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { ArrowLeftRight, Search, ArrowRight } from "lucide-react";
import { apiFetch, LawMapping } from "@/lib/api";
import { AuraBackground, GoldButton, JudicialCard } from "@/components/LegalUI";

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
    <div className="relative max-w-6xl mx-auto px-4 sm:px-6 py-10">
      <AuraBackground />

      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
        <div className="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.22em] text-gold-600 dark:text-gold-400">
          <ArrowLeftRight className="h-3.5 w-3.5" /> Statutory Knowledge Graph
        </div>
        <h1 className="font-serif text-3xl sm:text-5xl font-bold mt-1">
          Indian Criminal Law <span className="text-gold-gradient">Converter</span>
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-2 max-w-2xl">
          Instant bidirectional conversion across IPC 1860 ↔ BNS 2023, CrPC 1973 ↔ BNSS 2023, and Indian Evidence Act 1872 ↔ BSA 2023 (effective 1 July 2024).
        </p>
      </motion.div>

      {/* Exact Converter Bar */}
      <JudicialCard hoverLift={false} className="mt-8 p-5">
        <div className="grid sm:grid-cols-4 gap-3 items-center">
          <select
            value={act}
            onChange={(e) => setAct(e.target.value)}
            className="px-3.5 py-3 rounded-xl judicial-glass bg-white/90 dark:bg-[#0b0f19] text-sm focus:outline-none focus:border-gold-400"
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
            className="sm:col-span-2 px-4 py-3 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm focus:outline-none focus:border-gold-400"
          />
          <GoldButton onClick={convertExact} disabled={loading} className="w-full">
            Convert Section <ArrowRight className="h-4 w-4" />
          </GoldButton>
        </div>
      </JudicialCard>

      {/* Live Search */}
      <div className="mt-4 relative">
        <Search className="h-4 w-4 text-gold-500 absolute left-4 top-3.5" />
        <input
          value={searchQuery}
          onChange={(e) => {
            setSearchQuery(e.target.value);
            searchAll(e.target.value);
          }}
          placeholder="Search any offence or legal concept (murder, FIR, electronic evidence, anticipatory bail, snatching)..."
          className="w-full pl-11 pr-4 py-3 rounded-xl judicial-glass bg-white/80 dark:bg-[#0b0f19]/90 text-sm focus:outline-none focus:border-gold-400"
        />
      </div>

      {error && (
        <div className="mt-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/40 text-rose-500 text-sm">
          {error}
        </div>
      )}

      {/* Animated Mapping Cards */}
      <div className="mt-7 grid md:grid-cols-2 gap-5">
        {mappings.map((m, idx) => (
          <JudicialCard
            key={`${m.old_act}-${m.old_section}-${m.new_section}-${idx}`}
            delay={Math.min(idx * 0.03, 0.35)}
            className="p-6 space-y-3"
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-xs font-mono font-bold">
                <span className="px-2.5 py-1 rounded-lg bg-slate-200/80 dark:bg-slate-800/90 text-slate-700 dark:text-slate-300">
                  {m.old_act} {m.old_section}
                </span>
                <ArrowRight className="h-3.5 w-3.5 text-gold-500" />
                <span className="px-2.5 py-1 rounded-lg bg-gradient-to-r from-gold-500/20 to-amber-500/20 text-gold-700 dark:text-gold-300 border border-gold-500/40">
                  {m.new_act} {m.new_section}
                </span>
              </div>
              <span className="text-[11px] font-mono text-slate-400">Eff. {m.effective_date}</span>
            </div>
            <h3 className="font-serif text-xl font-bold">{m.subject}</h3>
            <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">{m.summary}</p>
            <div className="text-xs p-3 rounded-xl bg-emerald-500/10 text-emerald-800 dark:text-emerald-200 border border-emerald-500/25">
              <strong className="font-semibold">Key Reform Change:</strong> {m.key_changes}
            </div>
          </JudicialCard>
        ))}
      </div>
    </div>
  );
}
