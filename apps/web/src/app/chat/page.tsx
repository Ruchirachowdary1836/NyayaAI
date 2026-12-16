"use client";

import { useState } from "react";
import {
  Send,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  ThumbsUp,
  ThumbsDown,
  BookmarkPlus,
  Sparkles,
  UserCheck,
} from "lucide-react";
import {
  API_BASE,
  apiFetch,
  authHeaders,
  ChatResponse,
  ClaimVerification,
  setToken,
  TraceStep,
} from "@/lib/api";

const AGENTS = [
  { id: "", label: "Auto-Route (Orchestrator)" },
  { id: "legal_research", label: "Legal Research Agent" },
  { id: "client_intake", label: "Client Intake Agent" },
  { id: "case_strategy", label: "Case Strategy Agent" },
  { id: "legal_drafting", label: "Legal Drafting Agent" },
  { id: "compliance_review", label: "Compliance & Contract Review" },
];

const SAMPLE_PROMPTS = [
  "What replaced IPC 420 and CrPC 154 under BNS and BNSS 2023?",
  "What are Data Fiduciary obligations and penalties under the DPDP Act 2023?",
  "Is a post-termination non-compete clause valid under the Indian Contract Act?",
  "How is electronic evidence proved under Section 63 BSA and Arjun Panditrao?",
];

export default function ChatWorkspacePage() {
  const [query, setQuery] = useState("");
  const [agentRole, setAgentRole] = useState("");
  const [language, setLanguage] = useState("en");
  const [actFilter, setActFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const [liveTrace, setLiveTrace] = useState<TraceStep[]>([]);
  const [streamedText, setStreamedText] = useState("");
  const [result, setResult] = useState<ChatResponse | null>(null);
  const [selectedClaim, setSelectedClaim] = useState<ClaimVerification | null>(null);
  const [feedbackComment, setFeedbackComment] = useState("");
  const [feedbackStatus, setFeedbackStatus] = useState("");
  const [error, setError] = useState("");

  // Lightweight inline auth bar
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [signedInAs, setSignedInAs] = useState<string>("guest");

  async function handleLogin() {
    setError("");
    try {
      const res = await apiFetch<{ access_token: string; user: { username: string } }>(
        "/api/v1/auth/login",
        {
          method: "POST",
          body: JSON.stringify({ username, password }),
        }
      );
      setToken(res.access_token);
      setSignedInAs(res.user.username);
    } catch {
      try {
        const res = await apiFetch<{ access_token: string; user: { username: string } }>(
          "/api/v1/auth/register",
          {
            method: "POST",
            body: JSON.stringify({
              username,
              email: `${username}@nyayaai.local`,
              password,
            }),
          }
        );
        setToken(res.access_token);
        setSignedInAs(res.user.username);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Authentication failed");
      }
    }
  }

  async function runQuery(promptText?: string) {
    const q = (promptText ?? query).trim();
    if (!q) return;
    setQuery(q);
    setLoading(true);
    setError("");
    setLiveTrace([]);
    setStreamedText("");
    setResult(null);
    setSelectedClaim(null);
    setFeedbackStatus("");

    try {
      const res = await fetch(`${API_BASE}/api/v1/chat/stream`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({
          query: q,
          language,
          agent_role: agentRole || null,
          act: actFilter || null,
        }),
      });
      if (!res.ok || !res.body) {
        throw new Error(`API error (${res.status})`);
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() || "";

        for (const raw of events) {
          const lines = raw.split("\n");
          let evName = "message";
          let dataStr = "";
          for (const ln of lines) {
            if (ln.startsWith("event:")) evName = ln.slice(6).trim();
            if (ln.startsWith("data:")) dataStr += ln.slice(5).trim();
          }
          if (!dataStr) continue;
          const payload = JSON.parse(dataStr);
          if (evName === "trace") {
            setLiveTrace((prev) => [...prev, payload as TraceStep]);
          } else if (evName === "token") {
            setStreamedText((prev) => prev + String(payload.token || ""));
          } else if (evName === "complete") {
            setResult(payload as ChatResponse);
          }
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reach NyayaAI API");
    } finally {
      setLoading(false);
    }
  }

  async function submitFeedback(rating: "up" | "down") {
    if (!result) return;
    try {
      await apiFetch("/api/v1/feedback", {
        method: "POST",
        body: JSON.stringify({
          query: result.query,
          answer_excerpt: result.answer.slice(0, 300),
          rating,
          comment: feedbackComment,
        }),
      });
      setFeedbackStatus(`Saved ${rating === "up" ? "positive" : "negative"} feedback for eval review.`);
      setFeedbackComment("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Feedback failed");
    }
  }

  async function saveAsMatter() {
    if (!result) return;
    try {
      await apiFetch("/api/v1/matters", {
        method: "POST",
        body: JSON.stringify({
          title: result.query.slice(0, 120),
          category: result.agent_label,
          notes: result.answer.slice(0, 1200),
          citations: result.passages.map((p) => p.canonical_ref),
        }),
      });
      setFeedbackStatus("Saved to Saved Matters.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save matter");
    }
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
      {/* Top Bar: Session + Auth */}
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6 pb-4 border-b border-slate-200 dark:border-slate-800">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-amber-500" /> Verified Legal Assistant
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            LangGraph 5-Agent Orchestrator · Hybrid RAG + Reranker · Claim-Level Citation Verifier
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800">
            <UserCheck className="h-3.5 w-3.5 text-emerald-500" /> {signedInAs}
          </span>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="username"
            className="px-2.5 py-1 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent w-28"
          />
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="password (8+)"
            className="px-2.5 py-1 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent w-28"
          />
          <button
            onClick={handleLogin}
            className="px-3 py-1 rounded-lg bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 font-medium"
          >
            Sign In / Join
          </button>
        </div>
      </div>

      {/* Controls */}
      <div className="grid sm:grid-cols-3 gap-3 mb-4">
        <select
          value={agentRole}
          onChange={(e) => setAgentRole(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        >
          {AGENTS.map((a) => (
            <option key={a.id} value={a.id}>
              {a.label}
            </option>
          ))}
        </select>

        <select
          value={language}
          onChange={(e) => setLanguage(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        >
          <option value="en">Language: English</option>
          <option value="hi">Language: हिन्दी (Hindi)</option>
          <option value="te">Language: తెలుగు (Telugu)</option>
        </select>

        <select
          value={actFilter}
          onChange={(e) => setActFilter(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        >
          <option value="">All Statutes &amp; Judgments</option>
          <option value="BNS">BNS 2023</option>
          <option value="BNSS">BNSS 2023</option>
          <option value="BSA">BSA 2023</option>
          <option value="Constitution">Constitution of India</option>
          <option value="ICA">Indian Contract Act</option>
          <option value="IT Act">IT Act 2000</option>
          <option value="DPDP Act">DPDP Act 2023</option>
          <option value="CPA">Consumer Protection Act 2019</option>
        </select>
      </div>

      {/* Query Form */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          runQuery();
        }}
        className="flex gap-2 mb-4"
      >
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask an Indian law question in English, Hindi, or Telugu..."
          className="flex-1 px-4 py-3 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        />
        <button
          type="submit"
          disabled={loading}
          className="px-5 py-3 rounded-xl bg-amber-600 hover:bg-amber-700 disabled:opacity-50 text-white font-semibold text-sm inline-flex items-center gap-2"
        >
          <Send className="h-4 w-4" /> {loading ? "Verifying..." : "Ask"}
        </button>
      </form>

      {/* Sample Prompts */}
      <div className="flex flex-wrap gap-2 mb-6">
        {SAMPLE_PROMPTS.map((sp) => (
          <button
            key={sp}
            onClick={() => runQuery(sp)}
            className="text-xs px-3 py-1.5 rounded-full border border-slate-200 dark:border-slate-800 hover:border-amber-500 text-slate-600 dark:text-slate-300 transition"
          >
            {sp}
          </button>
        ))}
      </div>

      {error && (
        <div className="mb-4 p-3 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-300 dark:border-rose-800 text-rose-700 dark:text-rose-200 text-sm">
          {error}
        </div>
      )}

      {/* Main Split Workspace */}
      <div className="grid lg:grid-cols-3 gap-6">
        {/* Left 2 cols: Answer + Live Trace + Claims */}
        <div className="lg:col-span-2 space-y-5">
          {liveTrace.length > 0 && (
            <div className="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                Live LangGraph Agent Trace
              </div>
              <div className="space-y-1.5">
                {liveTrace.map((t, idx) => (
                  <div key={idx} className="flex items-center justify-between text-xs gap-2">
                    <span className="font-mono font-semibold text-amber-600 dark:text-amber-400">
                      [{t.node}] {t.agent}
                    </span>
                    <span className="text-slate-600 dark:text-slate-300 truncate flex-1">{t.detail}</span>
                    <span className="font-mono text-slate-400">{t.duration_ms}ms</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {(streamedText || result) && (
            <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/60">
              {result && (
                <div className="flex flex-wrap items-center justify-between gap-2 mb-4 pb-3 border-b border-slate-200 dark:border-slate-800 text-xs">
                  <span className="font-semibold text-amber-600 dark:text-amber-400">
                    {result.agent_label} · {result.model}
                  </span>
                  <div className="flex items-center gap-2">
                    <span
                      className={`px-2.5 py-0.5 rounded-full font-semibold ${
                        result.verification.overall_status === "verified"
                          ? "bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300"
                          : result.verification.overall_status === "partially_verified"
                          ? "bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300"
                          : "bg-rose-100 dark:bg-rose-950 text-rose-700 dark:text-rose-300"
                      }`}
                    >
                      {result.verification.overall_status.toUpperCase()} ({Math.round(result.verification.citation_accuracy * 100)}% citation accuracy)
                    </span>
                    <span className="text-slate-400">{result.latency_ms}ms</span>
                  </div>
                </div>
              )}

              <div className="whitespace-pre-wrap text-sm leading-relaxed text-slate-800 dark:text-slate-100">
                {result ? result.answer : streamedText}
              </div>

              {/* Claim-level Citation Chips */}
              {result && result.verification.claims.length > 0 && (
                <div className="mt-6 pt-4 border-t border-slate-200 dark:border-slate-800">
                  <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-3">
                    Verified Claims &amp; Citation Chips (click any chip to inspect source)
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {result.verification.claims.map((claim, idx) => {
                      const isVer = claim.status === "verified";
                      const isNotFound = claim.status === "not_found";
                      return (
                        <button
                          key={idx}
                          onClick={() => setSelectedClaim(claim)}
                          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition text-left ${
                            isVer
                              ? "bg-emerald-50 dark:bg-emerald-950/60 border-emerald-300 dark:border-emerald-800 text-emerald-800 dark:text-emerald-200"
                              : isNotFound
                              ? "bg-rose-50 dark:bg-rose-950/60 border-rose-300 dark:border-rose-800 text-rose-800 dark:text-rose-200"
                              : "bg-amber-50 dark:bg-amber-950/60 border-amber-300 dark:border-amber-800 text-amber-800 dark:text-amber-200"
                          }`}
                        >
                          {isVer ? (
                            <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                          ) : isNotFound ? (
                            <XCircle className="h-3.5 w-3.5 shrink-0" />
                          ) : (
                            <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                          )}
                          <span>
                            Claim {idx + 1}: {claim.citations[0]?.matched_ref || claim.status}
                          </span>
                        </button>
                      );
                    })}
                  </div>

                  {selectedClaim && (
                    <div className="mt-4 p-4 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 text-xs space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="font-bold uppercase">{selectedClaim.status}</span>
                        <span className="text-slate-400">
                          Entailment confidence: {Math.round(selectedClaim.confidence * 100)}%
                        </span>
                      </div>
                      <p className="text-slate-700 dark:text-slate-200">{selectedClaim.claim}</p>
                      <p className="text-slate-500">{selectedClaim.reason}</p>
                      {selectedClaim.evidence_snippet && (
                        <blockquote className="p-2.5 rounded-lg bg-white dark:bg-slate-900 border-l-2 border-amber-500 text-slate-600 dark:text-slate-300">
                          {selectedClaim.evidence_snippet}
                        </blockquote>
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* Feedback & Save Matter */}
              {result && (
                <div className="mt-6 pt-4 border-t border-slate-200 dark:border-slate-800 flex flex-wrap items-center gap-2">
                  <input
                    value={feedbackComment}
                    onChange={(e) => setFeedbackComment(e.target.value)}
                    placeholder="Optional feedback comment for lawyer review..."
                    className="flex-1 min-w-[200px] px-3 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-xs"
                  />
                  <button
                    onClick={() => submitFeedback("up")}
                    className="p-2 rounded-lg border border-slate-300 dark:border-slate-700 hover:bg-emerald-500/10"
                    title="Helpful"
                  >
                    <ThumbsUp className="h-4 w-4 text-emerald-500" />
                  </button>
                  <button
                    onClick={() => submitFeedback("down")}
                    className="p-2 rounded-lg border border-slate-300 dark:border-slate-700 hover:bg-rose-500/10"
                    title="Needs correction"
                  >
                    <ThumbsDown className="h-4 w-4 text-rose-500" />
                  </button>
                  <button
                    onClick={saveAsMatter}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
                  >
                    <BookmarkPlus className="h-3.5 w-3.5" /> Save Matter
                  </button>
                  {feedbackStatus && <span className="text-xs text-emerald-500">{feedbackStatus}</span>}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Right Col: Citation Panel & KG Mappings */}
        <div className="space-y-4">
          <div className="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50">
            <h2 className="text-sm font-bold mb-3">Retrieved Source Passages</h2>
            {!result || result.passages.length === 0 ? (
              <p className="text-xs text-slate-500">
                Ask a legal question to view ranked statutory sections and judgments with metadata.
              </p>
            ) : (
              <div className="space-y-3">
                {result.passages.map((p, idx) => (
                  <div
                    key={p.chunk_id}
                    className="p-3 rounded-xl bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-xs space-y-1"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold text-amber-600 dark:text-amber-400">
                        [{idx + 1}] {p.canonical_ref}
                      </span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                        {p.jurisdiction}
                      </span>
                    </div>
                    <div className="font-medium text-slate-700 dark:text-slate-200">{p.title}</div>
                    {p.supersedes && (
                      <div className="text-[11px] text-emerald-600 dark:text-emerald-400">
                        Supersedes: {p.supersedes}
                      </div>
                    )}
                    <p className="text-slate-600 dark:text-slate-400 line-clamp-4">{p.text}</p>
                  </div>
                ))}
              </div>
            )}
          </div>

          {result && result.kg_mappings.length > 0 && (
            <div className="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50">
              <h2 className="text-sm font-bold mb-3">BNS / BNSS / BSA KG Mappings</h2>
              <div className="space-y-2">
                {result.kg_mappings.map((m, i) => (
                  <div key={i} className="p-2.5 rounded-lg bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-xs">
                    <div className="font-semibold">
                      {m.old_act} {m.old_section} →{" "}
                      <span className="text-amber-500">
                        {m.new_act} {m.new_section}
                      </span>
                    </div>
                    <div className="text-slate-500 mt-0.5">{m.subject}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
