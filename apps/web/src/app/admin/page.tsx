"use client";

import { useEffect, useState } from "react";
import { Activity, Database, CheckCircle2, ArrowUpRight } from "lucide-react";
import { apiFetch } from "@/lib/api";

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
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <Activity className="h-5 w-5 text-amber-500" /> Admin &amp; MLOps Dashboard
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Corpus versioning, ingestion runs, CI-gated evaluation ablations, and human-in-the-loop feedback promotion.
        </p>
      </div>

      {error && <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950 text-rose-500 text-sm">{error}</div>}
      {msg && <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950 text-emerald-500 text-sm">{msg}</div>}

      {data && (
        <>
          {/* KPI Cards */}
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              ["Corpus Version", data.corpus_version, `${data.chunks_indexed} section-aware chunks`],
              ["Legal KG", `${data.kg_stats.sections || 0} Sections`, `${data.kg_stats.edges || 0} citation/supersession edges`],
              ["LLM Layer", data.llm_provider.toUpperCase(), data.llm_model],
              ["Cache & DPDP", data.cache_backend.toUpperCase(), `${data.dpdp_retention_days}-day retention policy`],
            ].map(([label, val, sub]) => (
              <div key={label} className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/60">
                <div className="text-xs text-slate-500 uppercase font-semibold">{label}</div>
                <div className="text-xl font-bold mt-1 text-amber-500">{val}</div>
                <div className="text-xs text-slate-500 mt-1">{sub}</div>
              </div>
            ))}
          </div>

          {/* Evaluation Ablation Table */}
          <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/60">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-lg">Evaluation Ablation Report (Measured)</h2>
              <span className="text-xs text-slate-500">
                {data.eval_metrics?.golden_set_size
                  ? `${data.eval_metrics.golden_set_size} golden QA items`
                  : "Run `make eval` to populate latest_metrics.json"}
              </span>
            </div>
            {data.eval_metrics?.ablations ? (
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead className="border-b border-slate-200 dark:border-slate-800 text-slate-500">
                    <tr>
                      <th className="py-2 pr-4">System</th>
                      <th className="py-2 pr-4">Recall@5</th>
                      <th className="py-2 pr-4">MRR</th>
                      <th className="py-2 pr-4">Faithfulness</th>
                      <th className="py-2 pr-4">Citation Acc.</th>
                      <th className="py-2 pr-4">Hallucination</th>
                      <th className="py-2 pr-4">p50 / p95 (ms)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.eval_metrics.ablations.map((row) => (
                      <tr key={row.name} className="border-b border-slate-100 dark:border-slate-800/60">
                        <td className="py-2.5 pr-4 font-semibold">{row.name}</td>
                        <td className="py-2.5 pr-4">{(row.recall_at_5 * 100).toFixed(1)}%</td>
                        <td className="py-2.5 pr-4">{row.mrr.toFixed(3)}</td>
                        <td className="py-2.5 pr-4">{(row.faithfulness * 100).toFixed(1)}%</td>
                        <td className="py-2.5 pr-4 font-semibold text-emerald-500">
                          {(row.citation_accuracy * 100).toFixed(1)}%
                        </td>
                        <td className="py-2.5 pr-4">{(row.hallucination_rate * 100).toFixed(1)}%</td>
                        <td className="py-2.5 pr-4 font-mono">
                          {row.latency_p50_ms.toFixed(1)} / {row.latency_p95_ms.toFixed(1)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-xs text-slate-500">No eval run recorded yet.</p>
            )}
          </div>

          {/* Ingestion Runs & Feedback Queue */}
          <div className="grid lg:grid-cols-2 gap-6">
            <div className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/60">
              <h2 className="font-bold text-base mb-3 flex items-center gap-2">
                <Database className="h-4 w-4 text-amber-500" /> Recent Ingestion Runs
              </h2>
              <div className="space-y-2 text-xs">
                {data.ingestion_runs.map((r) => (
                  <div key={r.run_id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950 flex items-center justify-between">
                    <div>
                      <div className="font-semibold">{r.corpus_version}</div>
                      <div className="text-slate-500">
                        {r.docs_processed} docs · {r.chunks_indexed} chunks
                      </div>
                    </div>
                    <span className="px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-600 dark:text-emerald-300 font-semibold">
                      {r.status}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/60">
              <h2 className="font-bold text-base mb-3">Feedback Queue (Promote to Eval Set)</h2>
              {data.feedback_queue.length === 0 ? (
                <p className="text-xs text-slate-500">No user feedback submitted yet.</p>
              ) : (
                <div className="space-y-2 text-xs">
                  {data.feedback_queue.map((f) => (
                    <div key={f.feedback_id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950 flex items-center justify-between gap-2">
                      <div>
                        <div className="font-semibold">{f.query}</div>
                        <div className="text-slate-500">
                          Rating: {f.rating} · {f.comment || "No comment"}
                        </div>
                      </div>
                      {f.promoted_to_eval ? (
                        <span className="inline-flex items-center gap-1 text-emerald-500 font-semibold shrink-0">
                          <CheckCircle2 className="h-3.5 w-3.5" /> Promoted
                        </span>
                      ) : (
                        <button
                          onClick={() => promote(f.feedback_id)}
                          className="px-2.5 py-1 rounded-lg bg-amber-600 text-white font-semibold shrink-0 inline-flex items-center gap-1"
                        >
                          Promote <ArrowUpRight className="h-3 w-3" />
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
