"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  FileWarning,
  Gavel,
  Files,
  Landmark,
  GitCompare,
  Download,
  AlertTriangle,
  CheckCircle2,
  ShieldAlert,
} from "lucide-react";
import { API_BASE, apiFetch, authHeaders } from "@/lib/api";
import {
  AuraBackground,
  GoldButton,
  JudicialCard,
  ObsidianButton,
} from "@/components/LegalUI";

type TabId = "redliner" | "bail" | "bundle" | "ecourts" | "gazette";

interface RedlineResult {
  title: string;
  clauses_scanned: number;
  risk_score: number;
  risk_rating: string;
  summary: { high: number; medium: number; low: number; total_findings: number };
  findings: Array<{
    clause_index: number;
    clause_excerpt: string;
    risk_level: string;
    issue: string;
    statutory_basis: string;
    suggested_redline: string;
  }>;
}

interface BailResult {
  found: boolean;
  detail?: string;
  offences?: Array<{
    act: string;
    section: string;
    old_equivalent: string;
    offence_name: string;
    max_punishment: string;
    cognizable: boolean;
    bailable: boolean;
    triable_by: string;
    antil_category: string;
    arnesh_kumar_applies: boolean;
  }>;
  overall_classification?: {
    bailable: boolean;
    cognizable: boolean;
    max_punishment_years: string;
    triable_by: string;
    arnesh_kumar_bnss35_applies: boolean;
    satender_antil_category: string;
  };
  recommended_remedies?: string[];
}

interface BundleResult {
  documents_analyzed: number;
  chronology: Array<{ date: string; document: string; event: string }>;
  contradictions: Array<{ type: string; documents: string; detail: string }>;
  cited_sections: string[];
  bns_bnss_bsa_conversions: Array<{ old: string; new: string; subject: string }>;
  precedent_audit: {
    overruled_count: number;
    overruled_alerts: Array<{ case_name: string; affecting_case: string; warning: string }>;
  };
  quashing_and_bail_grounds: string[];
}

interface GazetteDiff {
  diff_id: string;
  title: string;
  old_statute: string;
  new_statute: string;
  effective_date: string;
  old_text: string;
  new_text: string;
  impact_summary: string;
}

export default function LegalSuitePage() {
  const [tab, setTab] = useState<TabId>("redliner");

  // 1. Redliner state
  const [contractTitle, setContractTitle] = useState("Senior Engineer Employment Agreement");
  const [contractText, setContractText] = useState(
    "1. Non-Compete: The Employee shall not join any competitor or engage in any similar business for 24 months after termination.\n\n2. Penalty: Upon breach, Employee shall pay unconditional penalty of ten times entire salary as liquidated damages.\n\n3. Personal Data: Company collects and processes customer personal data and Aadhaar records without consent.\n\n4. Arbitration: Any dispute shall be referred to a sole arbitrator appointed by the Company."
  );
  const [redlineRes, setRedlineRes] = useState<RedlineResult | null>(null);

  // 2. Bail Matrix state
  const [bailSections, setBailSections] = useState("IPC 420, BNS 85");
  const [bailFacts, setBailFacts] = useState("Commercial dispute given criminal colour; seeking anticipatory bail or quashing.");
  const [bailRes, setBailRes] = useState<BailResult | null>(null);

  // 3. Bundle Analyzer state
  const [doc1Text, setDoc1Text] = useState(
    "FIR dated 10-08-2025 alleges cheating of Rs. 5,00,000 under IPC 420 and relies on WhatsApp chats without certificate. Witness A states accused was present at the spot."
  );
  const [doc2Text, setDoc2Text] = useState(
    "Chargesheet dated 22-09-2025 claims Rs. 8,50,000 was transferred and cites Shafhi Mohammad v. State of Himachal Pradesh. Witness B states accused was out of station on alibi."
  );
  const [bundleRes, setBundleRes] = useState<BundleResult | null>(null);

  // 4. eCourts & Precedents state
  const [cnr, setCnr] = useState("DLCT010012342024");
  const [cnrRes, setCnrRes] = useState<Record<string, unknown> | null>(null);
  const [briefText, setBriefText] = useState(
    "Opposing counsel relies on ADM Jabalpur v. Shivkant Shukla and Shafhi Mohammad v. State of Himachal Pradesh to oppose electronic certificate requirement."
  );
  const [precRes, setPrecRes] = useState<{
    overruled_count: number;
    overruled_alerts: Array<{ case_name: string; citation: string; affecting_case: string; warning: string }>;
    matches: Array<{ case_name: string; status: string; warning: string }>;
  } | null>(null);

  // 5. Gazette diffs
  const [diffs, setDiffs] = useState<GazetteDiff[]>([]);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    apiFetch<{ diffs: GazetteDiff[] }>("/api/v1/flagship/gazette/diffs")
      .then((r) => setDiffs(r.diffs))
      .catch(() => {});
  }, []);

  async function runRedline() {
    setBusy(true);
    setError("");
    try {
      const r = await apiFetch<RedlineResult>("/api/v1/flagship/redline", {
        method: "POST",
        body: JSON.stringify({ title: contractTitle, text: contractText }),
      });
      setRedlineRes(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Redline failed");
    } finally {
      setBusy(false);
    }
  }

  async function downloadRedlineDocx() {
    const res = await fetch(`${API_BASE}/api/v1/flagship/redline/export-docx`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({ title: contractTitle, text: contractText }),
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "nyayaai_redlined_agreement.docx";
    a.click();
    URL.revokeObjectURL(url);
  }

  async function runBail() {
    setBusy(true);
    setError("");
    try {
      const secs = bailSections.split(",").map((s) => s.trim()).filter(Boolean);
      const r = await apiFetch<BailResult>("/api/v1/flagship/bail-predict", {
        method: "POST",
        body: JSON.stringify({ sections: secs, facts: bailFacts, first_time_offender: true }),
      });
      setBailRes(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Bail prediction failed");
    } finally {
      setBusy(false);
    }
  }

  async function runBundle() {
    setBusy(true);
    setError("");
    try {
      const r = await apiFetch<BundleResult>("/api/v1/flagship/bundle-analyze", {
        method: "POST",
        body: JSON.stringify({
          documents: [
            { name: "FIR_Copy.pdf", text: doc1Text },
            { name: "Chargesheet_Witnesses.pdf", text: doc2Text },
          ],
        }),
      });
      setBundleRes(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Bundle analysis failed");
    } finally {
      setBusy(false);
    }
  }

  async function runEcourts() {
    setBusy(true);
    setError("");
    try {
      const r = await apiFetch<Record<string, unknown>>(`/api/v1/flagship/ecourts/${encodeURIComponent(cnr)}`);
      setCnrRes(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : "CNR lookup failed");
    } finally {
      setBusy(false);
    }
  }

  async function runPrecedentCheck() {
    setBusy(true);
    setError("");
    try {
      const r = await apiFetch<{
        overruled_count: number;
        overruled_alerts: Array<{ case_name: string; citation: string; affecting_case: string; warning: string }>;
        matches: Array<{ case_name: string; status: string; warning: string }>;
      }>("/api/v1/flagship/precedents/check", {
        method: "POST",
        body: JSON.stringify({ text: briefText }),
      });
      setPrecRes(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Precedent check failed");
    } finally {
      setBusy(false);
    }
  }

  const TABS: Array<{ id: TabId; label: string; icon: typeof FileWarning }> = [
    { id: "redliner", label: "Contract Redliner", icon: FileWarning },
    { id: "bail", label: "Bail & Sentencing", icon: Gavel },
    { id: "bundle", label: "Case Bundle Analyzer", icon: Files },
    { id: "ecourts", label: "eCourts & Overruled Check", icon: Landmark },
    { id: "gazette", label: "Gazette Diffs", icon: GitCompare },
  ];

  return (
    <div className="relative max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-7">
      <AuraBackground />

      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
        <div className="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.22em] text-gold-600 dark:text-gold-400">
          Flagship Indian Legal Intelligence
        </div>
        <h1 className="font-serif text-3xl sm:text-5xl font-bold mt-1">
          Senior Counsel <span className="text-gold-gradient">Legal Suite</span>
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
          AI Contract Redliner, Explainable BNS/BNSS Bail Matrix, Multi-Document Bundle Analyzer, eCourts CNR, Overruled Precedent Guard &amp; Gazette Diffs.
        </p>
      </motion.div>

      {/* Animated Tab Switcher */}
      <div className="flex flex-wrap gap-2">
        {TABS.map((t) => {
          const Icon = t.icon;
          const active = tab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`px-4 py-2.5 rounded-xl text-xs sm:text-sm font-semibold inline-flex items-center gap-2 transition ${
                active
                  ? "bg-gradient-to-r from-[#d49b2a] via-[#f0cd76] to-[#c4871d] text-[#0b0d12] shadow-lg shadow-gold-500/30"
                  : "judicial-glass text-slate-700 dark:text-slate-300 hover:border-gold-400"
              }`}
            >
              <Icon className="h-4 w-4" /> {t.label}
            </button>
          );
        })}
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/40 text-rose-500 text-sm">
          {error}
        </div>
      )}

      {/* TAB 1: CONTRACT REDLINER */}
      {tab === "redliner" && (
        <div className="grid lg:grid-cols-2 gap-6">
          <JudicialCard hoverLift={false} className="p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold">AI Indian Contract Redliner</h2>
            <input
              value={contractTitle}
              onChange={(e) => setContractTitle(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm"
            />
            <textarea
              rows={12}
              value={contractText}
              onChange={(e) => setContractText(e.target.value)}
              className="w-full p-4 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-xs font-mono leading-relaxed"
            />
            <div className="flex flex-wrap gap-3">
              <GoldButton onClick={runRedline} disabled={busy}>
                {busy ? "Scanning Clauses..." : "Run Clause Risk Audit"}
              </GoldButton>
              <ObsidianButton onClick={downloadRedlineDocx} disabled={!contractText.trim()}>
                <Download className="h-4 w-4 text-gold-500" /> Export Redlined DOCX
              </ObsidianButton>
            </div>
          </JudicialCard>

          <JudicialCard hoverLift={false} className="p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold">Risk Findings &amp; Redlines</h2>
            {!redlineRes ? (
              <p className="text-xs text-slate-500">
                Run the audit to detect Indian Contract Act §27 non-competes, §74 penalties, DPDP Act 2023 exposure, and Perkins Eastman invalid arbitration clauses.
              </p>
            ) : (
              <>
                <div className="flex items-center justify-between p-4 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/25">
                  <div>
                    <div className="text-xs text-slate-500 uppercase">Overall Rating</div>
                    <div className="font-serif text-2xl font-bold text-rose-500">{redlineRes.risk_rating}</div>
                  </div>
                  <div className="text-right font-mono text-xs">
                    <div>Score: {redlineRes.risk_score}/100</div>
                    <div className="text-slate-400">
                      High {redlineRes.summary.high} · Med {redlineRes.summary.medium} · Low {redlineRes.summary.low}
                    </div>
                  </div>
                </div>
                <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
                  {redlineRes.findings.map((f, i) => (
                    <div key={i} className="p-4 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/20 text-xs space-y-1.5">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold text-gold-600 dark:text-gold-300">
                          Clause {f.clause_index}: {f.issue}
                        </span>
                        <span className={`px-2 py-0.5 rounded-full font-bold text-[10px] ${f.risk_level === "HIGH" ? "bg-rose-500/20 text-rose-400" : "bg-amber-500/20 text-amber-400"}`}>
                          {f.risk_level}
                        </span>
                      </div>
                      <div className="font-mono text-[11px] text-slate-400">{f.statutory_basis}</div>
                      <div className="p-2.5 rounded-lg bg-emerald-500/10 border border-emerald-500/25 text-emerald-700 dark:text-emerald-200">
                        <strong>Suggested Redline:</strong> {f.suggested_redline}
                      </div>
                    </div>
                  ))}
                </div>
              </>
            )}
          </JudicialCard>
        </div>
      )}

      {/* TAB 2: BAIL & SENTENCING MATRIX */}
      {tab === "bail" && (
        <div className="grid lg:grid-cols-2 gap-6">
          <JudicialCard hoverLift={false} className="p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold">Explainable Bail &amp; Sentencing Matrix</h2>
            <div>
              <label className="block text-xs font-semibold mb-1">Charged Sections (BNS, IPC, IT Act, NI Act)</label>
              <input
                value={bailSections}
                onChange={(e) => setBailSections(e.target.value)}
                placeholder="e.g. IPC 420, BNS 85, BNS 103, IT Act 66D, NI Act 138"
                className="w-full px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm font-mono"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Brief Facts / Context</label>
              <textarea
                rows={4}
                value={bailFacts}
                onChange={(e) => setBailFacts(e.target.value)}
                className="w-full p-3.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm"
              />
            </div>
            <GoldButton onClick={runBail} disabled={busy}>
              {busy ? "Computing..." : "Predict Bail & Arrest Safeguards"}
            </GoldButton>
          </JudicialCard>

          <JudicialCard hoverLift={false} className="p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold">Statutory Classification</h2>
            {!bailRes ? (
              <p className="text-xs text-slate-500">Enter BNS/IPC sections to inspect Bailable/Cognizable status, Triable Court, Arnesh Kumar / BNSS §35(3) protection, and Satender Kumar Antil category.</p>
            ) : !bailRes.found ? (
              <p className="text-sm text-rose-500">{bailRes.detail}</p>
            ) : (
              <div className="space-y-4 text-xs">
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/20">
                    <div className="text-slate-400">Bailable Status</div>
                    <div className="font-bold text-sm mt-0.5 text-gold-500">
                      {bailRes.overall_classification?.bailable ? "BAILABLE (Right)" : "NON-BAILABLE"}
                    </div>
                  </div>
                  <div className="p-3 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/20">
                    <div className="text-slate-400">Arnesh Kumar / BNSS §35(3)</div>
                    <div className="font-bold text-sm mt-0.5 text-emerald-500">
                      {bailRes.overall_classification?.arnesh_kumar_bnss35_applies ? "APPLIES (No Auto-Arrest)" : "DOES NOT APPLY (>7 yrs)"}
                    </div>
                  </div>
                  <div className="p-3 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/20">
                    <div className="text-slate-400">Triable Court</div>
                    <div className="font-semibold mt-0.5">{bailRes.overall_classification?.triable_by}</div>
                  </div>
                  <div className="p-3 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/20">
                    <div className="text-slate-400">Max Punishment</div>
                    <div className="font-semibold mt-0.5">{bailRes.overall_classification?.max_punishment_years}</div>
                  </div>
                </div>
                <div className="space-y-2">
                  {bailRes.recommended_remedies?.map((rem, i) => (
                    <div key={i} className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/25 text-emerald-800 dark:text-emerald-200">
                      <CheckCircle2 className="h-3.5 w-3.5 inline mr-1.5 text-emerald-500" />
                      {rem}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </JudicialCard>
        </div>
      )}

      {/* TAB 3: CASE BUNDLE ANALYZER */}
      {tab === "bundle" && (
        <div className="grid lg:grid-cols-2 gap-6">
          <JudicialCard hoverLift={false} className="p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold">Multi-Document Case Bundle Analyzer</h2>
            <div>
              <label className="block text-xs font-semibold mb-1">Document 1 (FIR Copy)</label>
              <textarea rows={4} value={doc1Text} onChange={(e) => setDoc1Text(e.target.value)} className="w-full p-3 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-xs" />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Document 2 (Chargesheet / Witness Statements)</label>
              <textarea rows={4} value={doc2Text} onChange={(e) => setDoc2Text(e.target.value)} className="w-full p-3 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-xs" />
            </div>
            <GoldButton onClick={runBundle} disabled={busy}>
              {busy ? "Analyzing Bundle..." : "Generate Chronology, Contradictions & Quashing Grounds"}
            </GoldButton>
          </JudicialCard>

          <JudicialCard hoverLift={false} className="p-6 space-y-4 text-xs">
            <h2 className="font-serif text-2xl font-bold">Bundle Intelligence Report</h2>
            {!bundleRes ? (
              <p className="text-slate-500">Analyze FIR + Chargesheet + Witness statements to extract dates, detect contradictions, flag overruled citations, and build BNSS §528 quashing grounds.</p>
            ) : (
              <div className="space-y-4">
                {bundleRes.contradictions.length > 0 && (
                  <div className="space-y-2">
                    <div className="font-bold text-rose-500 uppercase">Contradictions Detected ({bundleRes.contradictions.length})</div>
                    {bundleRes.contradictions.map((c, i) => (
                      <div key={i} className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30">
                        <strong>{c.type} ({c.documents}):</strong> {c.detail}
                      </div>
                    ))}
                  </div>
                )}
                {bundleRes.precedent_audit.overruled_count > 0 && (
                  <div className="p-3 rounded-xl bg-amber-500/15 border border-amber-500/40">
                    <AlertTriangle className="h-4 w-4 inline mr-1 text-amber-500" />
                    <strong>Overruled Case Cited in Bundle:</strong>{" "}
                    {bundleRes.precedent_audit.overruled_alerts.map((a) => `${a.case_name} (overruled by ${a.affecting_case})`).join("; ")}
                  </div>
                )}
                <div>
                  <div className="font-bold text-gold-500 uppercase mb-1.5">Chronology / List of Dates ({bundleRes.chronology.length})</div>
                  {bundleRes.chronology.map((ch, i) => (
                    <div key={i} className="p-2 rounded-lg bg-white/60 dark:bg-[#080b13] mb-1">
                      <span className="font-mono font-bold text-gold-500">{ch.date}</span> ({ch.document}): {ch.event}
                    </div>
                  ))}
                </div>
                <div>
                  <div className="font-bold text-emerald-500 uppercase mb-1.5">BNSS §528 / Bhajan Lal Quashing &amp; Bail Grounds</div>
                  {bundleRes.quashing_and_bail_grounds.map((g, i) => (
                    <div key={i} className="p-2 rounded-lg bg-emerald-500/10 mb-1">{g}</div>
                  ))}
                </div>
              </div>
            )}
          </JudicialCard>
        </div>
      )}

      {/* TAB 4: ECOURTS CNR & OVERRULED PRECEDENT CHECKER */}
      {tab === "ecourts" && (
        <div className="grid lg:grid-cols-2 gap-6">
          <JudicialCard hoverLift={false} className="p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold">eCourts CNR Case Lookup</h2>
            <div className="flex gap-2">
              <input
                value={cnr}
                onChange={(e) => setCnr(e.target.value)}
                placeholder="16-char CNR e.g. DLCT010012342024"
                className="flex-1 px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm font-mono"
              />
              <GoldButton onClick={runEcourts} disabled={busy}>Lookup CNR</GoldButton>
            </div>
            {cnrRes && (
              <pre className="p-4 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/20 text-[11px] font-mono overflow-x-auto">
                {JSON.stringify(cnrRes, null, 2)}
              </pre>
            )}
          </JudicialCard>

          <JudicialCard hoverLift={false} className="p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold">Overruled Precedent Guard</h2>
            <textarea
              rows={4}
              value={briefText}
              onChange={(e) => setBriefText(e.target.value)}
              className="w-full p-3.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-xs"
            />
            <GoldButton onClick={runPrecedentCheck} disabled={busy}>Scan Brief for Overruled Judgments</GoldButton>
            {precRes && (
              <div className="space-y-2 text-xs">
                {precRes.overruled_alerts.map((a, i) => (
                  <div key={i} className="p-3.5 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-700 dark:text-rose-200">
                    <ShieldAlert className="h-4 w-4 inline mr-1.5 text-rose-500" />
                    <strong>{a.case_name} {a.citation}</strong> — {a.warning}
                  </div>
                ))}
              </div>
            )}
          </JudicialCard>
        </div>
      )}

      {/* TAB 5: GAZETTE DIFFS */}
      {tab === "gazette" && (
        <div className="space-y-5">
          {diffs.map((d) => (
            <JudicialCard key={d.diff_id} hoverLift={false} className="p-6 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-serif text-2xl font-bold">{d.title}</h3>
                <span className="text-xs font-mono text-gold-500">Effective {d.effective_date}</span>
              </div>
              <p className="text-xs text-emerald-600 dark:text-emerald-300 font-semibold">{d.impact_summary}</p>
              <div className="grid md:grid-cols-2 gap-4 text-xs">
                <div className="p-4 rounded-xl bg-rose-500/5 border border-rose-500/25">
                  <div className="font-mono font-bold text-rose-500 mb-1.5">OLD: {d.old_statute}</div>
                  <p className="whitespace-pre-wrap text-slate-600 dark:text-slate-300">{d.old_text}</p>
                </div>
                <div className="p-4 rounded-xl bg-emerald-500/5 border border-emerald-500/25">
                  <div className="font-mono font-bold text-emerald-500 mb-1.5">NEW: {d.new_statute}</div>
                  <p className="whitespace-pre-wrap text-slate-600 dark:text-slate-300">{d.new_text}</p>
                </div>
              </div>
            </JudicialCard>
          ))}
        </div>
      )}
    </div>
  );
}
