"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  Swords,
  History,
  ShieldCheck,
  Network,
  Fingerprint,
  Compass,
  Download,
  AlertTriangle,
  CheckCircle2,
  Upload,
} from "lucide-react";
import { API_BASE, apiFetch, authHeaders } from "@/lib/api";
import {
  AuraBackground,
  GoldButton,
  JudicialCard,
  ObsidianButton,
} from "@/components/LegalUI";

type FrontierTab = "moot" | "counterfactual" | "firewall" | "kg" | "bsa63" | "router";

interface KGNode {
  id: string;
  label: string;
  title: string;
  kind: string;
  status: string;
  year: number;
  warning?: string;
}

interface KGEdge {
  source: string;
  target: string;
  relation: string;
  notes: string;
}

export default function FrontierAIPage() {
  const [tab, setTab] = useState<FrontierTab>("moot");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // 1. Moot Court
  const [mootType, setMootType] = useState("Writ Petition");
  const [mootForum, setMootForum] = useState("High Court of Delhi");
  const [mootDraft, setMootDraft] = useState(
    "Petitioner challenges arbitrary account freeze under Article 21 and seeks quashing of FIR under CrPC 482. Petitioner relies on WhatsApp chats and cites ADM Jabalpur v. Shivkant Shukla."
  );
  const [mootRes, setMootRes] = useState<{
    admissibility_score: number;
    verdict_band: string;
    your_counsel: { strengths: string[] };
    opposing_counsel: { attacks: Array<{ ground: string; argument: string; authority: string }> };
    the_bench: { bench_questions: string[]; recommended_fixes: string[] };
  } | null>(null);

  // 2. Counterfactual
  const [cfDate, setCfDate] = useState("2024-05-15");
  const [cfSections, setCfSections] = useState("IPC 420, CrPC 154");
  const [cfRes, setCfRes] = useState<{
    regime: string;
    governing_substantive_law: string;
    governing_procedural_law: string;
    article_20_1_note: string;
    comparison_matrix: Array<{ dimension: string; pre_july_2024: string; post_july_2024: string }>;
  } | null>(null);

  // 3. Citation Firewall
  const [fwTitle, setFwTitle] = useState("Quashing Petition Draft");
  const [fwText, setFwText] = useState(
    "Under Section 482 CrPC and Section 420 IPC, the FIR deserves quashing. Reliance is placed on Shafhi Mohammad v. State of Himachal Pradesh and Section 999 BNS."
  );
  const [fwRes, setFwRes] = useState<{
    audit_id: string;
    firewall_status: string;
    repealed_count: number;
    overruled_count: number;
    fabricated_count: number;
    repealed_citations: Array<{ cited: string; replacement: string }>;
    overruled_judgments: Array<{ case_name: string; warning: string }>;
    fabricated_citations: Array<{ raw: string }>;
  } | null>(null);

  // 4. Interactive KG Explorer
  const [kgAct, setKgAct] = useState("");
  const [kgData, setKgData] = useState<{ nodes: KGNode[]; edges: KGEdge[] }>({ nodes: [], edges: [] });
  const [selectedNode, setSelectedNode] = useState<KGNode | null>(null);

  // 5. BSA §63(4) Client-Side SHA-256 Hash & Certificate
  const [bsaFile, setBsaFile] = useState("whatsapp_chat_export.txt");
  const [bsaSize, setBsaSize] = useState(48210);
  const [bsaHash, setBsaHash] = useState("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855");
  const [bsaCustodian, setBsaCustodian] = useState("Ramesh Kumar");
  const [bsaDevice, setBsaDevice] = useState("Apple iPhone 15 Pro (iOS 18, IMEI: 358912XXXXXXXXX)");
  const [bsaCase, setBsaCase] = useState("FIR No. 142/2025 — Cyber Crime PS, Hyderabad");
  const [bsaCertText, setBsaCertText] = useState("");

  // 6. Forum Router
  const [rDispute, setRDispute] = useState("consumer");
  const [rAmount, setRAmount] = useState("1200000");
  const [rState, setRState] = useState("Telangana");
  const [rCity, setRCity] = useState("Hyderabad");
  const [rDate, setRDate] = useState("2025-06-10");
  const [routerRes, setRouterRes] = useState<{
    recommended_forum: string;
    statutory_jurisdiction: string;
    limitation: { limitation_period: string; expiry_date?: string; authority: string };
    court_fee: { estimated_fee_inr: number; basis: string };
    filing_checklist: string[];
  } | null>(null);

  async function loadKG(actVal: string) {
    try {
      const q = actVal ? `?act=${encodeURIComponent(actVal)}` : "";
      const res = await apiFetch<{ nodes: KGNode[]; edges: KGEdge[] }>(`/api/v1/frontier/kg-explorer${q}`);
      setKgData(res);
      if (res.nodes.length > 0) setSelectedNode(res.nodes[0]);
    } catch {
      // ignore if offline
    }
  }

  useEffect(() => {
    loadKG("");
  }, []);

  async function computeClientSha256(file: File) {
    setBsaFile(file.name);
    setBsaSize(file.size);
    const buf = await file.arrayBuffer();
    const digest = await window.crypto.subtle.digest("SHA-256", buf);
    const hex = Array.from(new Uint8Array(digest))
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("");
    setBsaHash(hex);
  }

  async function downloadBlob(path: string, body: unknown, filename: string) {
    const res = await fetch(`${API_BASE}${path}`, {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify(body),
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  const TABS: Array<{ id: FrontierTab; label: string; icon: typeof Swords }> = [
    { id: "moot", label: "Moot Court AI", icon: Swords },
    { id: "counterfactual", label: "IPC vs BNS 2024", icon: History },
    { id: "firewall", label: "Citation Firewall", icon: ShieldCheck },
    { id: "kg", label: "KG Explorer", icon: Network },
    { id: "bsa63", label: "BSA §63(4) Hash", icon: Fingerprint },
    { id: "router", label: "Where Do I File?", icon: Compass },
  ];

  // Radial positions for up to 18 visible KG nodes in interactive SVG
  const visibleNodes = kgData.nodes.slice(0, 18);
  const cx = 310;
  const cy = 200;
  const nodePos: Record<string, { x: number; y: number }> = {};
  visibleNodes.forEach((n, idx) => {
    const angle = (2 * Math.PI * idx) / Math.max(visibleNodes.length, 1);
    const rad = n.kind.includes("judgment") ? 155 : 95;
    nodePos[n.id] = { x: cx + rad * Math.cos(angle), y: cy + rad * Math.sin(angle) };
  });

  return (
    <div className="relative max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-7">
      <AuraBackground />

      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
        <div className="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.22em] text-gold-600 dark:text-gold-400">
          First-in-India Frontier Legal Intelligence
        </div>
        <h1 className="font-serif text-3xl sm:text-5xl font-bold mt-1">
          NyayaAI <span className="text-gold-gradient">Frontier Lab</span>
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
          Adversarial 3-Agent Moot Court, Article 20(1) IPC-vs-BNS Counterfactual, Citation Firewall, Interactive KG Explorer, Client-Side BSA §63(4) Hasher &amp; Forum Router.
        </p>
      </motion.div>

      <div className="flex flex-wrap gap-2">
        {TABS.map((t) => {
          const Icon = t.icon;
          const active = tab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => {
                setTab(t.id);
                setError("");
              }}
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

      {/* TAB 1: MOOT COURT SIMULATOR */}
      {tab === "moot" && (
        <div className="grid lg:grid-cols-2 gap-6">
          <JudicialCard hoverLift={false} className="p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold">Adversarial 3-Agent Moot Court</h2>
            <div className="grid sm:grid-cols-2 gap-3">
              <input value={mootType} onChange={(e) => setMootType(e.target.value)} className="px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm" />
              <input value={mootForum} onChange={(e) => setMootForum(e.target.value)} className="px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm" />
            </div>
            <textarea rows={9} value={mootDraft} onChange={(e) => setMootDraft(e.target.value)} className="w-full p-4 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-xs font-mono" />
            <GoldButton
              disabled={busy}
              onClick={async () => {
                setBusy(true);
                try {
                  setMootRes(
                    await apiFetch("/api/v1/frontier/moot-court", {
                      method: "POST",
                      body: JSON.stringify({ draft_text: mootDraft, filing_type: mootType, forum: mootForum }),
                    })
                  );
                } catch (e) {
                  setError(e instanceof Error ? e.message : "Moot court failed");
                } finally {
                  setBusy(false);
                }
              }}
            >
              {busy ? "Convening Bench..." : "Stress-Test Filing Before Bench"}
            </GoldButton>
          </JudicialCard>

          <JudicialCard hoverLift={false} className="p-6 space-y-4 text-xs">
            <h2 className="font-serif text-2xl font-bold">Courtroom Simulation Verdict</h2>
            {!mootRes ? (
              <p className="text-slate-500">Submit your petition to pit Your Counsel against Opposing Counsel and the Hon&apos;ble Bench.</p>
            ) : (
              <div className="space-y-4">
                <div className="flex items-center justify-between p-4 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/30">
                  <div>
                    <div className="text-slate-400 uppercase text-[10px]">Admissibility Score</div>
                    <div className="font-serif text-3xl font-bold text-gold-gradient">{mootRes.admissibility_score}/100</div>
                  </div>
                  <span className="px-3 py-1 rounded-full bg-amber-500/15 text-amber-500 font-bold">{mootRes.verdict_band}</span>
                </div>
                <div>
                  <div className="font-bold text-rose-500 uppercase mb-1.5">Opposing Counsel Attacks ({mootRes.opposing_counsel.attacks.length})</div>
                  {mootRes.opposing_counsel.attacks.map((a, i) => (
                    <div key={i} className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/25 mb-2">
                      <strong>{a.ground}:</strong> {a.argument}{" "}
                      <span className="font-mono text-[10px] text-rose-400">[{a.authority}]</span>
                    </div>
                  ))}
                </div>
                <div>
                  <div className="font-bold text-gold-500 uppercase mb-1.5">Bench Questions from the Judge</div>
                  {mootRes.the_bench.bench_questions.map((q, i) => (
                    <div key={i} className="p-2.5 rounded-lg bg-white/60 dark:bg-[#080b13] mb-1.5">Q{i + 1}. {q}</div>
                  ))}
                </div>
              </div>
            )}
          </JudicialCard>
        </div>
      )}

      {/* TAB 2: COUNTERFACTUAL */}
      {tab === "counterfactual" && (
        <div className="space-y-6">
          <JudicialCard hoverLift={false} className="p-6">
            <h2 className="font-serif text-2xl font-bold mb-4">Statutory Counterfactual (Before vs After 1 July 2024)</h2>
            <div className="grid sm:grid-cols-3 gap-3 items-end">
              <div>
                <label className="block text-xs font-semibold mb-1">Date of Alleged Offence</label>
                <input type="date" value={cfDate} onChange={(e) => setCfDate(e.target.value)} className="w-full px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm" />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Sections (comma-separated)</label>
                <input value={cfSections} onChange={(e) => setCfSections(e.target.value)} className="w-full px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm font-mono" />
              </div>
              <GoldButton
                disabled={busy}
                onClick={async () => {
                  setBusy(true);
                  try {
                    setCfRes(
                      await apiFetch("/api/v1/frontier/counterfactual", {
                        method: "POST",
                        body: JSON.stringify({
                          offence_date: cfDate,
                          sections: cfSections.split(",").map((s) => s.trim()).filter(Boolean),
                        }),
                      })
                    );
                  } finally {
                    setBusy(false);
                  }
                }}
              >
                Run Art. 20(1) &amp; BNSS §531 Analysis
              </GoldButton>
            </div>
          </JudicialCard>

          {cfRes && (
            <JudicialCard hoverLift={false} className="p-6 space-y-4 text-xs">
              <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/35 text-amber-700 dark:text-amber-200">
                <strong>{cfRes.governing_substantive_law}</strong> — {cfRes.article_20_1_note}
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left">
                  <thead className="border-b border-gold-500/25 text-gold-500 uppercase text-[10px]">
                    <tr>
                      <th className="py-2 pr-4">Dimension</th>
                      <th className="py-2 pr-4">Pre-1 July 2024 (IPC/CrPC/IEA)</th>
                      <th className="py-2">Post-1 July 2024 (BNS/BNSS/BSA)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {cfRes.comparison_matrix.map((row) => (
                      <tr key={row.dimension} className="border-b border-gold-500/10">
                        <td className="py-3 pr-4 font-semibold">{row.dimension}</td>
                        <td className="py-3 pr-4 text-slate-500">{row.pre_july_2024}</td>
                        <td className="py-3 text-emerald-600 dark:text-emerald-300">{row.post_july_2024}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </JudicialCard>
          )}
        </div>
      )}

      {/* TAB 3: CITATION FIREWALL */}
      {tab === "firewall" && (
        <div className="grid lg:grid-cols-2 gap-6">
          <JudicialCard hoverLift={false} className="p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold">Court-Filing Citation Firewall</h2>
            <input value={fwTitle} onChange={(e) => setFwTitle(e.target.value)} className="w-full px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm" />
            <textarea rows={9} value={fwText} onChange={(e) => setFwText(e.target.value)} className="w-full p-4 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-xs font-mono" />
            <div className="flex flex-wrap gap-2">
              <GoldButton
                disabled={busy}
                onClick={async () => {
                  setBusy(true);
                  try {
                    setFwRes(
                      await apiFetch("/api/v1/frontier/firewall/audit", {
                        method: "POST",
                        body: JSON.stringify({ title: fwTitle, text: fwText }),
                      })
                    );
                  } finally {
                    setBusy(false);
                  }
                }}
              >
                Run Pre-Filing Audit
              </GoldButton>
              <ObsidianButton onClick={() => downloadBlob("/api/v1/frontier/firewall/certificate-pdf", { title: fwTitle, text: fwText }, "NyayaAI_Firewall_Certificate.pdf")}>
                <Download className="h-4 w-4 text-gold-500" /> Signed Certificate PDF
              </ObsidianButton>
              <ObsidianButton onClick={() => downloadBlob("/api/v1/frontier/firewall/fixed-docx", { title: fwTitle, text: fwText }, "NyayaAI_Fixed_Filing.docx")}>
                <Download className="h-4 w-4 text-emerald-500" /> Auto-Fixed DOCX
              </ObsidianButton>
            </div>
          </JudicialCard>

          <JudicialCard hoverLift={false} className="p-6 space-y-4 text-xs">
            <h2 className="font-serif text-2xl font-bold">Firewall Verdict</h2>
            {!fwRes ? (
              <p className="text-slate-500">Audit any filing before submission to catch repealed IPC/CrPC sections, overruled judgments, and fabricated citations.</p>
            ) : (
              <div className="space-y-3">
                <div className="p-4 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/30 flex justify-between items-center">
                  <span className="font-bold text-rose-500">{fwRes.firewall_status}</span>
                  <span className="font-mono text-[11px] text-gold-500">{fwRes.audit_id}</span>
                </div>
                <div className="grid grid-cols-3 gap-2 text-center">
                  <div className="p-3 rounded-xl bg-amber-500/10"><strong>{fwRes.repealed_count}</strong><div className="text-[10px]">Repealed</div></div>
                  <div className="p-3 rounded-xl bg-rose-500/10"><strong>{fwRes.overruled_count}</strong><div className="text-[10px]">Overruled</div></div>
                  <div className="p-3 rounded-xl bg-rose-500/20"><strong>{fwRes.fabricated_count}</strong><div className="text-[10px]">Not found</div></div>
                </div>
                {fwRes.overruled_judgments.map((o, i) => (
                  <div key={i} className="p-3 rounded-xl bg-rose-500/15 border border-rose-500/35">
                    <AlertTriangle className="h-3.5 w-3.5 inline mr-1 text-rose-500" />
                    <strong>{o.case_name}:</strong> {o.warning}
                  </div>
                ))}
                {fwRes.repealed_citations.map((r, i) => (
                  <div key={i} className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/30">
                    <strong>{r.cited}</strong> → Auto-updated to <strong>{r.replacement}</strong>
                  </div>
                ))}
                {fwRes.fabricated_citations.map((c, i) => (
                  <div key={i} className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30">
                    <strong>{c.raw}</strong>: not found in NyayaAI&apos;s records. It may be fabricated, or a real authority we do not hold. Check it against an official reporter.
                  </div>
                ))}
              </div>
            )}
          </JudicialCard>
        </div>
      )}

      {/* TAB 4: INTERACTIVE KG EXPLORER */}
      {tab === "kg" && (
        <div className="grid lg:grid-cols-3 gap-6">
          <JudicialCard hoverLift={false} className="lg:col-span-2 p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-serif text-2xl font-bold">Interactive Precedent &amp; Statute Graph</h2>
              <select
                value={kgAct}
                onChange={(e) => {
                  setKgAct(e.target.value);
                  loadKG(e.target.value);
                }}
                className="px-3 py-1.5 rounded-lg judicial-glass bg-white/90 dark:bg-[#080b13] text-xs"
              >
                <option value="">All Acts &amp; Precedents</option>
                <option value="BNS">BNS 2023</option>
                <option value="BNSS">BNSS 2023</option>
                <option value="BSA">BSA 2023</option>
                <option value="COI">Constitution</option>
              </select>
            </div>
            <svg viewBox="0 0 620 400" className="w-full h-[380px] rounded-xl bg-[#070a12] border border-gold-500/25">
              {kgData.edges.map((e, i) => {
                const a = nodePos[e.source];
                const b = nodePos[e.target];
                if (!a || !b) return null;
                const stroke = e.relation === "OVERRULED_BY" ? "#f43f5e" : e.relation === "SUPERSEDES" ? "#dfaa38" : "#10b981";
                return <line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke={stroke} strokeOpacity="0.45" strokeWidth="1.5" />;
              })}
              {visibleNodes.map((n) => {
                const p = nodePos[n.id];
                if (!p) return null;
                const fill =
                  n.kind === "overruled_judgment"
                    ? "#e11d48"
                    : n.kind === "judgment"
                    ? "#10b981"
                    : n.status === "REPEALED"
                    ? "#64748b"
                    : "#dfaa38";
                const isSel = selectedNode?.id === n.id;
                return (
                  <g key={n.id} onClick={() => setSelectedNode(n)} className="cursor-pointer">
                    <circle cx={p.x} cy={p.y} r={isSel ? 13 : 9} fill={fill} stroke="#fff" strokeWidth={isSel ? 2.5 : 1} />
                    <text x={p.x} y={p.y + 21} textAnchor="middle" fill="#e2e8f0" fontSize="8.5" fontFamily="monospace">
                      {n.label.slice(0, 14)}
                    </text>
                  </g>
                );
              })}
            </svg>
            <div className="flex flex-wrap gap-4 text-[11px] text-slate-400">
              <span>● <strong className="text-gold-400">Gold</strong> = In-Force Statute</span>
              <span>● <strong className="text-emerald-400">Emerald</strong> = Good-Law Precedent</span>
              <span>● <strong className="text-rose-400">Crimson</strong> = Overruled Judgment</span>
              <span>● <strong className="text-slate-400">Slate</strong> = Repealed Act</span>
            </div>
          </JudicialCard>

          <JudicialCard hoverLift={false} className="p-6 space-y-3 text-xs">
            <h2 className="font-serif text-xl font-bold">Selected Node Inspector</h2>
            {selectedNode ? (
              <div className="space-y-2.5">
                <div className="font-mono text-gold-500 font-bold">{selectedNode.id}</div>
                <div className="font-serif text-lg font-bold">{selectedNode.title}</div>
                <div className="inline-block px-2.5 py-0.5 rounded-full bg-gold-500/15 text-gold-400 font-semibold">
                  {selectedNode.status} ({selectedNode.year})
                </div>
                {selectedNode.warning && (
                  <p className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30">{selectedNode.warning}</p>
                )}
              </div>
            ) : (
              <p className="text-slate-500">Click any node in the graph to inspect its legal status and connected authorities.</p>
            )}
          </JudicialCard>
        </div>
      )}

      {/* TAB 5: BSA SECTION 63(4) CLIENT-SIDE SHA-256 HASHER & CERTIFICATE */}
      {tab === "bsa63" && (
        <div className="grid lg:grid-cols-2 gap-6">
          <JudicialCard hoverLift={false} className="p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold">Section 63(4) BSA Evidence Hash &amp; Certificate</h2>
            <p className="text-xs text-slate-500">
              Drop any WhatsApp export, CCTV clip, email, or PDF below — SHA-256 is computed <strong>100% locally in your browser</strong> (zero file upload for complete client privacy).
            </p>
            <label className="flex items-center justify-center gap-2 p-5 rounded-xl border-2 border-dashed border-gold-500/40 hover:border-gold-400 cursor-pointer text-xs font-semibold text-gold-600 dark:text-gold-300">
              <Upload className="h-4 w-4" /> Select Local Evidence File to Compute SHA-256
              <input
                type="file"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) computeClientSha256(f);
                }}
              />
            </label>
            <div className="p-3 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/25 font-mono text-[11px] break-all">
              <div><strong>File:</strong> {bsaFile} ({bsaSize} bytes)</div>
              <div className="text-emerald-500 mt-1"><strong>SHA-256:</strong> {bsaHash}</div>
            </div>
            <input value={bsaCustodian} onChange={(e) => setBsaCustodian(e.target.value)} placeholder="Custodian Name" className="w-full px-3.5 py-2 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm" />
            <input value={bsaDevice} onChange={(e) => setBsaDevice(e.target.value)} placeholder="Device Make/Model/IMEI" className="w-full px-3.5 py-2 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm" />
            <input value={bsaCase} onChange={(e) => setBsaCase(e.target.value)} placeholder="Case Title / FIR No." className="w-full px-3.5 py-2 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm" />
            <div className="flex flex-wrap gap-2">
              <GoldButton
                onClick={async () => {
                  const r = await apiFetch<{ content: string }>("/api/v1/frontier/bsa63/certificate", {
                    method: "POST",
                    body: JSON.stringify({
                      custodian_name: bsaCustodian,
                      device_description: bsaDevice,
                      filename: bsaFile,
                      file_size_bytes: bsaSize,
                      sha256_hash: bsaHash,
                      case_title: bsaCase,
                    }),
                  });
                  setBsaCertText(r.content);
                }}
              >
                Preview Schedule Certificate
              </GoldButton>
              <ObsidianButton
                onClick={() =>
                  downloadBlob(
                    "/api/v1/frontier/bsa63/export",
                    { custodian_name: bsaCustodian, device_description: bsaDevice, filename: bsaFile, file_size_bytes: bsaSize, sha256_hash: bsaHash, case_title: bsaCase, format: "pdf" },
                    "BSA_Section_63_4_Certificate.pdf"
                  )
                }
              >
                <Download className="h-4 w-4 text-gold-500" /> Export PDF
              </ObsidianButton>
              <ObsidianButton
                onClick={() =>
                  downloadBlob(
                    "/api/v1/frontier/bsa63/export",
                    { custodian_name: bsaCustodian, device_description: bsaDevice, filename: bsaFile, file_size_bytes: bsaSize, sha256_hash: bsaHash, case_title: bsaCase, format: "docx" },
                    "BSA_Section_63_4_Certificate.docx"
                  )
                }
              >
                <Download className="h-4 w-4 text-emerald-500" /> Export DOCX
              </ObsidianButton>
            </div>
          </JudicialCard>

          <JudicialCard hoverLift={false} className="p-6">
            <h2 className="font-serif text-xl font-bold mb-3">Statutory Schedule Certificate Preview</h2>
            <pre className="p-4 rounded-xl bg-[#fdfbf6] dark:bg-[#070a12] border border-gold-500/25 font-mono text-[11px] whitespace-pre-wrap leading-relaxed min-h-[380px]">
              {bsaCertText || "Click 'Preview Schedule Certificate' or export directly to PDF / DOCX."}
            </pre>
          </JudicialCard>
        </div>
      )}

      {/* TAB 6: FORUM ROUTER ("WHERE DO I FILE TODAY?") */}
      {tab === "router" && (
        <div className="grid lg:grid-cols-2 gap-6">
          <JudicialCard hoverLift={false} className="p-6 space-y-4">
            <h2 className="font-serif text-2xl font-bold">Where Do I File Today? (Forum Router)</h2>
            <select value={rDispute} onChange={(e) => setRDispute(e.target.value)} className="w-full px-3.5 py-2.5 rounded-xl judicial-glass bg-white/90 dark:bg-[#0b0f19] text-sm">
              <option value="consumer">Consumer Dispute (CPA 2019)</option>
              <option value="cheque_bounce">Cheque Bounce (NI Act §138)</option>
              <option value="commercial_contract">Commercial Contract Breach</option>
              <option value="writ">Writ Petition (Art. 226 / 32)</option>
              <option value="insolvency_ibc">Corporate Insolvency (IBC §7/§9)</option>
            </select>
            <div className="grid sm:grid-cols-2 gap-3">
              <input value={rAmount} onChange={(e) => setRAmount(e.target.value)} placeholder="Claim Amount (INR)" className="px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm" />
              <input type="date" value={rDate} onChange={(e) => setRDate(e.target.value)} className="px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm" />
              <input value={rCity} onChange={(e) => setRCity(e.target.value)} placeholder="City" className="px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm" />
              <input value={rState} onChange={(e) => setRState(e.target.value)} placeholder="State" className="px-3.5 py-2.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#080b13] text-sm" />
            </div>
            <GoldButton
              disabled={busy}
              onClick={async () => {
                setBusy(true);
                try {
                  setRouterRes(
                    await apiFetch("/api/v1/frontier/forum-router", {
                      method: "POST",
                      body: JSON.stringify({
                        dispute_type: rDispute,
                        claim_amount_inr: Number(rAmount) || 0,
                        state: rState,
                        city: rCity,
                        cause_of_action_date: rDate,
                      }),
                    })
                  );
                } finally {
                  setBusy(false);
                }
              }}
            >
              Compute Exact Forum, Deadline &amp; Fee
            </GoldButton>
          </JudicialCard>

          <JudicialCard hoverLift={false} className="p-6 space-y-4 text-xs">
            <h2 className="font-serif text-2xl font-bold">Filing Jurisdiction &amp; Checklist</h2>
            {!routerRes ? (
              <p className="text-slate-500">Enter claim value, dispute type, and cause-of-action date to determine exact court, deadline, and statutory filing fee.</p>
            ) : (
              <div className="space-y-3">
                <div className="p-4 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/30">
                  <div className="text-[10px] uppercase text-gold-500 font-semibold">Competent Forum</div>
                  <div className="font-serif text-xl font-bold mt-0.5">{routerRes.recommended_forum}</div>
                  <div className="text-slate-400 mt-1">{routerRes.statutory_jurisdiction}</div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/20">
                    <div className="text-slate-400">Limitation Period</div>
                    <div className="font-bold text-gold-500">{routerRes.limitation.limitation_period}</div>
                    {routerRes.limitation.expiry_date && <div className="font-mono text-[10px]">Deadline: {routerRes.limitation.expiry_date}</div>}
                  </div>
                  <div className="p-3 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/20">
                    <div className="text-slate-400">Estimated Court Fee</div>
                    <div className="font-bold text-emerald-500">Rs. {routerRes.court_fee.estimated_fee_inr}</div>
                    <div className="text-[10px] text-slate-400">{routerRes.court_fee.basis}</div>
                  </div>
                </div>
                <div>
                  <div className="font-bold text-gold-500 uppercase mb-1.5">Mandatory Filing Checklist</div>
                  {routerRes.filing_checklist.map((item, i) => (
                    <div key={i} className="p-2.5 rounded-lg bg-emerald-500/10 mb-1.5">
                      <CheckCircle2 className="h-3.5 w-3.5 inline mr-1.5 text-emerald-500" />
                      {item}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </JudicialCard>
        </div>
      )}
    </div>
  );
}
