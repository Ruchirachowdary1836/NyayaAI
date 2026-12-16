"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Activity, Database, CheckCircle2, ArrowUpRight } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { AuraBackground, GoldButton, JudicialCard } from "@/components/LegalUI";

interface AdminOverview {
  corpus_version: string;
  chunks_indexed: number;
  kg_stats: Record<string, number>;
  cache_backend: string;
  llm_provider: string;
  llm_model: string;
  dpdp_retention_days: number;
  ingestion_runs: Array<{
    run_id: string;
    corpus_version: string;
    docs_processed: number;
    chunks_indexed: number;
    status: string;
    finished_at: string;
  }>;
  feedback_queue: Array<{
    feedback_id: string;
    owner: string;
    query: string;
    rating: string;
    comment: string;
    promoted_to_eval: boolean;
  }>;
  eval_metrics: {
    generated_at?: string;
    golden_set_size?: number;
    ablations?: Array<{
      name: string;
      recall_at_5: number;
      mrr: number;
      faithfulness: number;
      citation_accuracy: number;
      hallucination_rate: number;
      latency_p50_ms: number;
      latency_p95_ms: number;
      cost_per_query_usd: number;
    }>;
  };
}

export default function AdminDashboardPage() {
  const [data, setData] = useState<AdminOverview | null>(null);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");

  async function load() {
    try {
      const res = await apiFetch<AdminOverview>("/api/v1/admin/overview");
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load admin overview");
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function promote(feedbackId: string) {
    await apiFetch(`/api/v1/feedback/${feedbackId}/promote`, { method: "POST" });
    setMsg(`Promoted feedback ${feedbackId.slice(0, 8)} to pending evaluation review queue.`);
    load();
  }

  return (
    <div className="relative max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-8">
      <AuraBackground />

      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}>
        <div className="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.22em] text-gold-600 dark:text-gold-400">
          <Activity className="h-3.5 w-3.5" /> Telemetry &amp; Evaluation Governance
        </div>
        <h1 className="font-serif text-3xl sm:text-5xl font-bold mt-1">
          MLOps Command <span className="text-gold-gradient">Center</span>
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
          Corpus versioning, ingestion history, CI-gated ablation metrics, and human-in-the-loop feedback promotion.
        </p>
      </motion.div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/35 text-rose-500 text-sm">
          {error}
        </div>
      )}
      {msg && (
        <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/35 text-emerald-500 text-sm">
          {msg}
        </div>
      )}

      {data && (
        <>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {[
              ["Corpus Version", data.corpus_version, `${data.chunks_indexed} section-aware chunks`],
              ["Legal Knowledge Graph", `${data.kg_stats.sections || 0} Sections`, `${data.kg_stats.edges || 0} citation/supersession edges`],
              ["LLM Provider", data.llm_provider.toUpperCase(), data.llm_model],
              ["Cache & DPDP", data.cache_backend.toUpperCase(), `${data.dpdp_retention_days}-day retention policy`],
            ].map(([label, val, sub], idx) => (
              <JudicialCard key={label} delay={idx * 0.06} className="p-6">
                <div className="text-[11px] text-slate-500 uppercase tracking-wider font-semibold">
                  {label}
                </div>
                <div className="font-serif text-2xl font-bold mt-1.5 text-gold-gradient">{val}</div>
                <div className="text-xs text-slate-500 mt-1">{sub}</div>
              </JudicialCard>
            ))}
          </div>

          <JudicialCard hoverLift={false} className="p-6 sm:p-7">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-5">
              <h2 className="font-serif text-2xl font-bold">Evaluation Ablation Report (Measured)</h2>
              <span className="text-xs font-mono text-gold-600 dark:text-gold-400">
                {data.eval_metrics?.golden_set_size
                  ? `${data.eval_metrics.golden_set_size} golden QA items`
                  : "Run `make eval` to populate latest_metrics.json"}
              </span>
            </div>
            {data.eval_metrics?.ablations ? (
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="border-b border-gold-500/25 text-gold-700 dark:text-gold-300 uppercase tracking-wider text-[10px]">
                    <tr>
                      <th className="py-3 pr-4">System Configuration</th>
                      <th className="py-3 pr-4">Recall@5</th>
                      <th className="py-3 pr-4">MRR</th>
                      <th className="py-3 pr-4">Faithfulness</th>
                      <th className="py-3 pr-4">Citation Acc.</th>
                      <th className="py-3 pr-4">Hallucination</th>
                      <th className="py-3 pr-4">p50 / p95 (ms)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.eval_metrics.ablations.map((row) => (
                      <tr
                        key={row.name}
                        className="border-b border-gold-500/10 hover:bg-gold-500/5 transition"
                      >
                        <td className="py-3 pr-4 font-semibold">{row.name}</td>
                        <td className="py-3 pr-4 font-mono">{(row.recall_at_5 * 100).toFixed(1)}%</td>
                        <td className="py-3 pr-4 font-mono">{row.mrr.toFixed(3)}</td>
                        <td className="py-3 pr-4 font-mono">{(row.faithfulness * 100).toFixed(1)}%</td>
                        <td className="py-3 pr-4 font-mono font-bold text-emerald-500">
                          {(row.citation_accuracy * 100).toFixed(1)}%
                        </td>
                        <td className="py-3 pr-4 font-mono">{(row.hallucination_rate * 100).toFixed(1)}%</td>
                        <td className="py-3 pr-4 font-mono">
                          {row.latency_p50_ms.toFixed(2)} / {row.latency_p95_ms.toFixed(2)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-xs text-slate-500">No eval run recorded yet.</p>
            )}
          </JudicialCard>

          <div className="grid lg:grid-cols-2 gap-6">
            <JudicialCard hoverLift={false} className="p-6">
              <h2 className="font-serif text-xl font-bold mb-4 flex items-center gap-2">
                <Database className="h-4 w-4 text-gold-500" /> Recent Ingestion Runs
              </h2>
              <div className="space-y-2.5 text-xs">
                {data.ingestion_runs.map((r) => (
                  <div
                    key={r.run_id}
                    className="p-3.5 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/15 flex items-center justify-between"
                  >
                    <div>
                      <div className="font-mono font-semibold">{r.corpus_version}</div>
                      <div className="text-slate-500 mt-0.5">
                        {r.docs_processed} docs · {r.chunks_indexed} chunks
                      </div>
                    </div>
                    <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border border-emerald-500/30 font-semibold">
                      {r.status}
                    </span>
                  </div>
                ))}
              </div>
            </JudicialCard>

            <JudicialCard hoverLift={false} className="p-6">
              <h2 className="font-serif text-xl font-bold mb-4">
                Feedback Queue (Promote to Eval Set)
              </h2>
              {data.feedback_queue.length === 0 ? (
                <p className="text-xs text-slate-500">No counsel feedback submitted yet.</p>
              ) : (
                <div className="space-y-2.5 text-xs">
                  {data.feedback_queue.map((f) => (
                    <div
                      key={f.feedback_id}
                      className="p-3.5 rounded-xl bg-white/70 dark:bg-[#080b13] border border-gold-500/15 flex items-center justify-between gap-3"
                    >
                      <div>
                        <div className="font-semibold">{f.query}</div>
                        <div className="text-slate-500 mt-0.5">
                          Rating: {f.rating} · {f.comment || "No comment"}
                        </div>
                      </div>
                      {f.promoted_to_eval ? (
                        <span className="inline-flex items-center gap-1 text-emerald-500 font-semibold shrink-0">
                          <CheckCircle2 className="h-3.5 w-3.5" /> Promoted
                        </span>
                      ) : (
                        <GoldButton onClick={() => promote(f.feedback_id)} size="sm">
                          Promote <ArrowUpRight className="h-3 w-3" />
                        </GoldButton>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </JudicialCard>
          </div>
        </>
      )}
    </div>
  );
}
