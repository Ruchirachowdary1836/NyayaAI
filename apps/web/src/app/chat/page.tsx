"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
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
  Scale,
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
import {
  AuraBackground,
  GoldButton,
  JudicialCard,
  ObsidianButton,
} from "@/components/LegalUI";

const AGENTS = [
  { id: "", label: "Auto-Route (Senior Orchestrator)" },
  { id: "legal_research", label: "Legal Research Counsel" },
  { id: "client_intake", label: "Client Intake Counsel" },
  { id: "case_strategy", label: "Litigation & Case Strategy" },
  { id: "legal_drafting", label: "Legal Drafting Counsel" },
  { id: "compliance_review", label: "Contract & DPDP Compliance" },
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

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [signedInAs, setSignedInAs] = useState<string>("guest");

  async function handleLogin() {
    setError("");
    try {
      const res = await apiFetch<{ access_token: string; user: { username: string } }>(
        "/api/v1/auth/login",
        { method: "POST", body: JSON.stringify({ username, password }) }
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
      if (!res.ok || !res.body) throw new Error(`API error (${res.status})`);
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
          if (evName === "trace") setLiveTrace((prev) => [...prev, payload as TraceStep]);
          else if (evName === "token") setStreamedText((prev) => prev + String(payload.token || ""));
          else if (evName === "complete") setResult(payload as ChatResponse);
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
      setFeedbackStatus(`Recorded ${rating === "up" ? "endorsement" : "correction"} for eval review.`);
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
      setFeedbackStatus("Archived to Matters Vault.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save matter");
    }
  }

  return (
    <div className="relative max-w-7xl mx-auto px-4 sm:px-6 py-8">
      <AuraBackground />

      {/* Header & Executive Auth Bar */}
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex flex-wrap items-center justify-between gap-4 mb-6 pb-5 border-b border-gold-500/20"
      >
        <div>
          <div className="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.2em] text-gold-600 dark:text-gold-400">
            <Scale className="h-3.5 w-3.5" /> Interactive Legal Chambers
          </div>
          <h1 className="font-serif text-3xl sm:text-4xl font-bold mt-1">
            Verified Legal <span className="text-gold-gradient">Counsel</span>
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full judicial-glass font-medium">
            <UserCheck className="h-3.5 w-3.5 text-emerald-500" /> {signedInAs}
          </span>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="username"
            className="px-3 py-1.5 rounded-lg judicial-glass bg-transparent w-28 focus:outline-none focus:border-gold-400"
          />
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="password"
            className="px-3 py-1.5 rounded-lg judicial-glass bg-transparent w-28 focus:outline-none focus:border-gold-400"
          />
          <ObsidianButton onClick={handleLogin} size="sm">
            Sign In / Join
          </ObsidianButton>
        </div>
      </motion.div>

      {/* Filter & Agent Controls */}
      <div className="grid sm:grid-cols-3 gap-3 mb-4">
        <select
          value={agentRole}
          onChange={(e) => setAgentRole(e.target.value)}
          className="px-3.5 py-2.5 rounded-xl judicial-glass bg-white/90 dark:bg-[#0b0f19] text-sm focus:outline-none focus:border-gold-400"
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
          className="px-3.5 py-2.5 rounded-xl judicial-glass bg-white/90 dark:bg-[#0b0f19] text-sm focus:outline-none focus:border-gold-400"
        >
          <option value="en">Language: English</option>
          <option value="hi">Language: हिन्दी (Hindi)</option>
          <option value="te">Language: తెలుగు (Telugu)</option>
          <option value="ta">Language: தமிழ் (Tamil)</option>
          <option value="kn">Language: ಕನ್ನಡ (Kannada)</option>
          <option value="mr">Language: मराठी (Marathi)</option>
          <option value="bn">Language: বাংলা (Bengali)</option>
        </select>

        <select
          value={actFilter}
          onChange={(e) => setActFilter(e.target.value)}
          className="px-3.5 py-2.5 rounded-xl judicial-glass bg-white/90 dark:bg-[#0b0f19] text-sm focus:outline-none focus:border-gold-400"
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

      {/* Query Bar */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          runQuery();
        }}
        className="flex flex-col sm:flex-row gap-3 mb-4"
      >
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Pose a question of Indian law in English, Hindi, or Telugu..."
          className="flex-1 px-4 py-3.5 rounded-xl judicial-glass bg-white/80 dark:bg-[#0b0f19]/90 text-sm focus:outline-none focus:border-gold-400"
        />
        <GoldButton type="submit" disabled={loading} size="lg">
          <Send className="h-4 w-4" /> {loading ? "Auditing Citations..." : "Consult NyayaAI"}
        </GoldButton>
      </form>

      {/* Sample Prompts */}
      <div className="flex flex-wrap gap-2 mb-7">
        {SAMPLE_PROMPTS.map((sp) => (
          <motion.button
            key={sp}
            whileHover={{ scale: 1.02, y: -1 }}
            whileTap={{ scale: 0.98 }}
            onClick={() => runQuery(sp)}
            className="text-xs px-3.5 py-1.5 rounded-full judicial-glass hover:border-gold-400/70 text-slate-600 dark:text-slate-300 transition"
          >
            <Sparkles className="h-3 w-3 inline mr-1.5 text-gold-500" />
            {sp}
          </motion.button>
        ))}
      </div>

      {error && (
        <div className="mb-5 p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/40 text-rose-600 dark:text-rose-200 text-sm">
          {error}
        </div>
      )}

      {/* Split Workspace */}
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-5">
          {/* Animated Live LangGraph Trace */}
          <AnimatePresence>
            {liveTrace.length > 0 && (
              <JudicialCard hoverLift={false} className="p-5">
                <div className="text-[11px] font-semibold uppercase tracking-[0.2em] text-gold-600 dark:text-gold-400 mb-3">
                  Live LangGraph Audit Trail
                </div>
                <div className="space-y-2">
                  {liveTrace.map((t, idx) => (
                    <motion.div
                      key={idx}
                      initial={{ opacity: 0, x: -12 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ duration: 0.25 }}
                      className="flex items-center justify-between text-xs gap-3 p-2 rounded-lg bg-white/60 dark:bg-[#080b13]/80 border border-gold-500/15"
                    >
                      <span className="font-mono font-semibold text-gold-600 dark:text-gold-300 shrink-0">
                        [{t.node}] {t.agent}
                      </span>
                      <span className="text-slate-600 dark:text-slate-300 truncate flex-1">
                        {t.detail}
                      </span>
                      <span className="font-mono text-[11px] text-slate-400 shrink-0">
                        {t.duration_ms}ms
                      </span>
                    </motion.div>
                  ))}
                </div>
              </JudicialCard>
            )}
          </AnimatePresence>

          {/* Answer Card */}
          {(streamedText || result) && (
            <JudicialCard hoverLift={false} className="p-6 sm:p-7">
              {result && (
                <div className="flex flex-wrap items-center justify-between gap-2 mb-5 pb-4 border-b border-gold-500/20 text-xs">
                  <span className="font-serif text-base font-bold text-gold-700 dark:text-gold-300">
                    {result.agent_label}{" "}
                    <span className="font-mono text-[11px] font-normal text-slate-400">
                      · {result.model}
                    </span>
                  </span>
                  <div className="flex items-center gap-2">
                    <span
                      className={`px-3 py-1 rounded-full font-semibold ${
                        result.verification.overall_status === "verified"
                          ? "bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border border-emerald-500/35"
                          : result.verification.overall_status === "partially_verified"
                          ? "bg-amber-500/15 text-amber-600 dark:text-amber-300 border border-amber-500/35"
                          : "bg-rose-500/15 text-rose-600 dark:text-rose-300 border border-rose-500/35"
                      }`}
                    >
                      {result.verification.overall_status.toUpperCase()} (
                      {Math.round(result.verification.citation_accuracy * 100)}% accuracy)
                    </span>
                    <span className="font-mono text-slate-400">{result.latency_ms}ms</span>
                  </div>
                </div>
              )}

              <div className="whitespace-pre-wrap text-sm sm:text-[15px] leading-relaxed text-slate-800 dark:text-slate-100">
                {result ? result.answer : streamedText}
              </div>

              {/* Signature Citation Chips */}
              {result && result.verification.claims.length > 0 && (
                <div className="mt-6 pt-5 border-t border-gold-500/20">
                  <div className="text-[11px] font-semibold uppercase tracking-[0.2em] text-gold-600 dark:text-gold-400 mb-3">
                    Verified Claims &amp; Citation Chips (click to inspect authority)
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {result.verification.claims.map((claim, idx) => {
                      const isVer = claim.status === "verified";
                      const isNotFound = claim.status === "not_found";
                      return (
                        <motion.button
                          key={idx}
                          whileHover={{ scale: 1.04 }}
                          whileTap={{ scale: 0.96 }}
                          onClick={() => setSelectedClaim(claim)}
                          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border transition text-left ${
                            isVer
                              ? "bg-emerald-500/15 border-emerald-500/40 text-emerald-700 dark:text-emerald-200"
                              : isNotFound
                              ? "bg-rose-500/15 border-rose-500/40 text-rose-700 dark:text-rose-200"
                              : "bg-amber-500/15 border-amber-500/40 text-amber-700 dark:text-amber-200"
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
                        </motion.button>
                      );
                    })}
                  </div>

                  <AnimatePresence mode="wait">
                    {selectedClaim && (
                      <motion.div
                        key={selectedClaim.claim.slice(0, 32)}
                        initial={{ opacity: 0, y: 8 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -6 }}
                        className="mt-4 p-4 rounded-xl bg-white/80 dark:bg-[#070a12] border border-gold-500/30 text-xs space-y-2"
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-mono font-bold uppercase text-gold-600 dark:text-gold-400">
                            {selectedClaim.status}
                          </span>
                          <span className="text-slate-400">
                            Entailment: {Math.round(selectedClaim.confidence * 100)}%
                          </span>
                        </div>
                        <p className="text-slate-800 dark:text-slate-100">{selectedClaim.claim}</p>
                        <p className="text-slate-500">{selectedClaim.reason}</p>
                        {selectedClaim.evidence_snippet && (
                          <blockquote className="p-3 rounded-lg bg-gold-500/5 border-l-2 border-gold-500 text-slate-700 dark:text-slate-300">
                            {selectedClaim.evidence_snippet}
                          </blockquote>
                        )}
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              )}

              {/* Feedback & Archive */}
              {result && (
                <div className="mt-6 pt-5 border-t border-gold-500/20 flex flex-wrap items-center gap-2">
                  <input
                    value={feedbackComment}
                    onChange={(e) => setFeedbackComment(e.target.value)}
                    placeholder="Add counsel feedback for eval promotion..."
                    className="flex-1 min-w-[200px] px-3 py-2 rounded-lg judicial-glass bg-transparent text-xs focus:outline-none focus:border-gold-400"
                  />
                  <ObsidianButton onClick={() => submitFeedback("up")} size="sm">
                    <ThumbsUp className="h-3.5 w-3.5 text-emerald-500" />
                  </ObsidianButton>
                  <ObsidianButton onClick={() => submitFeedback("down")} size="sm">
                    <ThumbsDown className="h-3.5 w-3.5 text-rose-500" />
                  </ObsidianButton>
                  <GoldButton onClick={saveAsMatter} size="sm">
                    <BookmarkPlus className="h-3.5 w-3.5" /> Save Matter
                  </GoldButton>
                  {feedbackStatus && (
                    <span className="text-xs text-emerald-500 font-medium">{feedbackStatus}</span>
                  )}
                </div>
              )}
            </JudicialCard>
          )}
        </div>

        {/* Right Column: Authorities & KG */}
        <div className="space-y-5">
          <JudicialCard hoverLift={false} className="p-5">
            <h2 className="font-serif text-lg font-bold mb-3">Cited Statutory Authorities</h2>
            {!result || result.passages.length === 0 ? (
              <p className="text-xs text-slate-500 leading-relaxed">
                Submit a legal query to inspect ranked Indian statutory provisions and Supreme Court holdings with metadata.
              </p>
            ) : (
              <div className="space-y-3">
                {result.passages.map((p, idx) => (
                  <motion.div
                    key={p.chunk_id}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: idx * 0.05 }}
                    className="p-3.5 rounded-xl bg-white/70 dark:bg-[#080b13]/90 border border-gold-500/20 text-xs space-y-1.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono font-bold text-gold-600 dark:text-gold-400">
                        [{idx + 1}] {p.canonical_ref}
                      </span>
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-gold-500/10 text-gold-700 dark:text-gold-300">
                        {p.jurisdiction}
                      </span>
                    </div>
                    <div className="font-semibold text-slate-800 dark:text-slate-100">{p.title}</div>
                    {p.supersedes && (
                      <div className="text-[11px] text-emerald-600 dark:text-emerald-400 font-medium">
                        Supersedes: {p.supersedes}
                      </div>
                    )}
                    <p className="text-slate-600 dark:text-slate-400 line-clamp-4">{p.text}</p>
                  </motion.div>
                ))}
              </div>
            )}
          </JudicialCard>

          {result && result.kg_mappings.length > 0 && (
            <JudicialCard hoverLift={false} className="p-5">
              <h2 className="font-serif text-lg font-bold mb-3">2023 Reform KG Mappings</h2>
              <div className="space-y-2">
                {result.kg_mappings.map((m, i) => (
                  <div
                    key={i}
                    className="p-3 rounded-xl bg-white/70 dark:bg-[#080b13]/90 border border-gold-500/20 text-xs"
                  >
                    <div className="font-mono font-semibold">
                      {m.old_act} {m.old_section} →{" "}
                      <span className="text-gold-500">
                        {m.new_act} {m.new_section}
                      </span>
                    </div>
                    <div className="text-slate-500 mt-0.5">{m.subject}</div>
                  </div>
                ))}
              </div>
            </JudicialCard>
          )}
        </div>
      </div>
    </div>
  );
}
