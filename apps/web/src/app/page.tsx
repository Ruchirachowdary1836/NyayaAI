import Link from "next/link";
import {
  CheckCircle2,
  ArrowRight,
  ArrowLeftRight,
  FileText,
  Globe2,
  ShieldCheck,
  Cpu,
  BarChart3,
  BookOpen,
} from "lucide-react";

const FEATURES = [
  {
    icon: ShieldCheck,
    title: "Verified-Citation RAG Engine",
    desc: "Every cited section number, constitutional article, and Supreme Court precedent is extracted and checked against the corpus + KG. Unsupported claims are flagged or blocked before display.",
  },
  {
    icon: ArrowLeftRight,
    title: "IPC → BNS / CrPC → BNSS / IEA → BSA",
    desc: "Built-in Legal Knowledge Graph with bidirectional conversion across India's 2023 criminal law reforms (effective 1 July 2024), highlighting substantive sentencing & procedural changes.",
  },
  {
    icon: Cpu,
    title: "5-Agent LangGraph Orchestrator",
    desc: "Stateful Planner routes to Client Intake, Legal Research, Case Strategy, Legal Drafting, or Compliance & Contract Review — audited by Critic and Verifier nodes with live SSE traces.",
  },
  {
    icon: FileText,
    title: "Document Drafting Studio (DOCX/PDF)",
    desc: "Generate structured FIR drafts (Section 173 BNSS), Legal Notices, Civil Plaints, Writ Petitions (Art. 226/32), and DPDP Compliance Memos with one-click DOCX & PDF export.",
  },
  {
    icon: Globe2,
    title: "Multilingual (English, Hindi, Telugu)",
    desc: "Ask questions and receive grounded legal analysis in English, हिन्दी (Hindi), or తెలుగు (Telugu) with automatic script detection and optional Whisper voice transcription.",
  },
  {
    icon: BarChart3,
    title: "CI-Gated Evals & Full MLOps",
    desc: "110+ golden-set Indian law QA benchmark, ablation tracking (Base vs BM25 vs Hybrid+Reranker vs +Verifier), Prometheus/Grafana metrics, Langfuse traces, MLflow registry & DPDP controls.",
  },
];

const FAQS = [
  {
    q: "Is NyayaAI a substitute for an advocate or formal legal advice?",
    a: "No. NyayaAI is strictly an informational research and drafting assistant. Always have drafts and legal strategies reviewed by an advocate enrolled with a Bar Council.",
  },
  {
    q: "How does the Citation Verifier prevent hallucinated BNS or IPC sections?",
    a: "After generation, our verifier parses every section reference (e.g., Section 103 BNS, Article 21, Section 63 BSA), case name (X v. Y), and passage marker [n], checks existence in our indexed corpus and Legal Knowledge Graph, and scores claim-to-evidence entailment. Every claim is labeled Verified, Unsupported, or Not Found.",
  },
  {
    q: "Can I run NyayaAI locally without paid OpenAI or Anthropic API keys?",
    a: "Yes. NyayaAI defaults to a free-tier-friendly provider-agnostic LLM layer (Groq, Gemini, Ollama, or local grounded extractive synthesis) and runs hybrid BM25 + local dense embeddings with zero mandatory paid APIs.",
  },
  {
    q: "How does NyayaAI handle privacy under India's DPDP Act, 2023?",
    a: "Operational logs automatically redact Aadhaar, PAN, phone numbers, and emails. Retrieved text is sanitized against prompt injection, and users have dedicated endpoints for DPDP Section 11 data access export and Section 12 data erasure.",
  },
];

export default function LandingPage() {
  return (
    <div className="bg-white dark:bg-slate-950">
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-slate-200 dark:border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-20 lg:py-28">
          <div className="max-w-3xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300 border border-amber-300/60 dark:border-amber-800 mb-6">
              <CheckCircle2 className="h-3.5 w-3.5" />
              <span>Every Citation Checked Against Verified Indian Statutes &amp; Judgments</span>
            </div>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight leading-tight">
              Indian Legal Intelligence with{" "}
              <span className="text-amber-600 dark:text-amber-400">Verified Citations</span>
            </h1>
            <p className="mt-6 text-lg text-slate-600 dark:text-slate-300 leading-relaxed">
              NyayaAI is a production multi-agent RAG platform for Indian law — BNS 2023, BNSS 2023, BSA 2023, Constitution of India, Indian Contract Act, IT Act, DPDP Act 2023, Consumer Protection Act, and Supreme Court precedents — in English, Hindi, and Telugu.
            </p>
            <div className="mt-8 flex flex-wrap gap-4">
              <Link
                href="/chat"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-amber-600 hover:bg-amber-700 text-white font-semibold shadow-lg shadow-amber-600/20 transition"
              >
                Launch Legal Assistant <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/converter"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-900 font-semibold transition"
              >
                Try IPC → BNS Converter
              </Link>
              <Link
                href="/drafting"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-900 font-semibold transition"
              >
                Open Drafting Studio
              </Link>
            </div>
          </div>

          {/* Live Citation Chip Preview Card */}
          <div className="mt-12 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/70 p-6 shadow-xl">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 dark:text-slate-400 mb-3">
              <span className="font-mono">TRACE: Planner → Hybrid RAG+Reranker → Legal Research Agent → Critic → Citation Verifier</span>
              <span className="px-2.5 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 font-semibold">
                100% Claims Verified
              </span>
            </div>
            <p className="text-sm sm:text-base text-slate-800 dark:text-slate-200 leading-relaxed">
              Under{" "}
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-100 dark:bg-emerald-900/60 text-emerald-800 dark:text-emerald-200 font-semibold text-xs border border-emerald-300 dark:border-emerald-700">
                ✓ Section 318(4) BNS
              </span>{" "}
              (superseding IPC Section 420 effective 1 July 2024), cheating and dishonestly inducing delivery of property is punishable with imprisonment up to 7 years and fine. For cognizable complaints,{" "}
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-100 dark:bg-emerald-900/60 text-emerald-800 dark:text-emerald-200 font-semibold text-xs border border-emerald-300 dark:border-emerald-700">
                ✓ Section 173 BNSS
              </span>{" "}
              codifies Zero FIR and e-FIR registration, consistent with{" "}
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-emerald-100 dark:bg-emerald-900/60 text-emerald-800 dark:text-emerald-200 font-semibold text-xs border border-emerald-300 dark:border-emerald-700">
                ✓ Lalita Kumari v. Govt. of UP (2014) 2 SCC 1
              </span>
              .
            </p>
          </div>
        </div>
      </section>

      {/* Problem Section */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-16 border-b border-slate-200 dark:border-slate-800">
        <div className="grid md:grid-cols-3 gap-6">
          <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/40">
            <h3 className="font-bold text-lg text-rose-600 dark:text-rose-400">The 2023 Law Transition Gap</h3>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
              On 1 July 2024, India replaced IPC, CrPC, and IEA with BNS, BNSS, and BSA. Generic LLMs routinely confuse old IPC 420 / CrPC 154 numbers with new BNS 318 / BNSS 173 sections.
            </p>
          </div>
          <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/40">
            <h3 className="font-bold text-lg text-amber-600 dark:text-amber-400">Fabricated Case &amp; Section Citations</h3>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
              Unverified generative answers risk citing non-existent subsections or misstating Supreme Court holdings. NyayaAI verifies every single claim against corpus text before output.
            </p>
          </div>
          <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/40">
            <h3 className="font-bold text-lg text-emerald-600 dark:text-emerald-400">Multilingual Access &amp; DPDP Safety</h3>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
              Legal research in India spans English, Hindi, and Telugu — while handling sensitive client facts requiring PII redaction, prompt-injection defense, and DPDP Act 2023 compliance.
            </p>
          </div>
        </div>
      </section>

      {/* Feature Grid */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-16 border-b border-slate-200 dark:border-slate-800">
        <h2 className="text-3xl font-bold tracking-tight">Production Architecture &amp; Capabilities</h2>
        <p className="mt-2 text-slate-600 dark:text-slate-400">
          Built end-to-end as a full-stack ML platform — not a thin prompt wrapper.
        </p>
        <div className="mt-10 grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {FEATURES.map((f) => {
            const Icon = f.icon;
            return (
              <div
                key={f.title}
                className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/50 hover:border-amber-500/60 transition"
              >
                <div className="w-10 h-10 rounded-xl bg-amber-100 dark:bg-amber-950 text-amber-700 dark:text-amber-300 flex items-center justify-center mb-4">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="font-bold text-lg">{f.title}</h3>
                <p className="mt-2 text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Architecture Flow */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-16 border-b border-slate-200 dark:border-slate-800">
        <h2 className="text-3xl font-bold tracking-tight">How NyayaAI Verifies Every Answer</h2>
        <div className="mt-8 grid sm:grid-cols-5 gap-4">
          {[
            ["1. Planner", "Detects EN/HI/TE, sanitizes input, routes to 1 of 5 specialist agents"],
            ["2. Hybrid RAG + KG", "BM25 + Dense + RRF + Reranker + IPC↔BNS Knowledge Graph"],
            ["3. Specialist Agent", "Calls statute lookup, limitation, court-fee, or drafting tools"],
            ["4. Legal Critic", "Audits BNS/BNSS/BSA completeness and inline [n] grounding"],
            ["5. Citation Verifier", "Checks every section & case vs corpus; flags or retries"],
          ].map(([title, desc]) => (
            <div key={title} className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50">
              <div className="font-bold text-amber-600 dark:text-amber-400 text-sm">{title}</div>
              <p className="mt-1.5 text-xs text-slate-600 dark:text-slate-300 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Evaluation Story Banner */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-16 border-b border-slate-200 dark:border-slate-800">
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/60 p-8 flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6">
          <div>
            <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-amber-600 dark:text-amber-400">
              <BookOpen className="h-4 w-4" /> CI-Gated Golden Set Evaluation
            </div>
            <h2 className="mt-2 text-2xl font-bold">Measured, Reproducible Benchmarks — Zero Fabricated Numbers</h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300 max-w-2xl">
              Every PR runs our 110+ question Indian law golden set across 4 ablation stages (Base LLM, RAG BM25, RAG + Hybrid + Reranker, RAG + Reranker + Citation Verifier) and auto-generates <code className="px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-800">docs/eval_report.md</code>.
            </p>
          </div>
          <Link
            href="/admin"
            className="shrink-0 inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-slate-900 dark:bg-white text-white dark:text-slate-950 font-semibold text-sm hover:opacity-90 transition"
          >
            View Live MLOps &amp; Eval Dashboard <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>

      {/* FAQ */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-16 border-b border-slate-200 dark:border-slate-800">
        <h2 className="text-3xl font-bold tracking-tight mb-8">Frequently Asked Questions</h2>
        <div className="grid md:grid-cols-2 gap-6">
          {FAQS.map((item) => (
            <div key={item.q} className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/40">
              <h3 className="font-semibold text-base">{item.q}</h3>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{item.a}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer className="max-w-7xl mx-auto px-4 sm:px-6 py-10 text-sm text-slate-500 dark:text-slate-400 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <p className="font-semibold text-slate-700 dark:text-slate-200">NyayaAI v2.0 — Indian Legal Multi-Agent RAG Platform</p>
          <p className="text-xs mt-1">
            Disclaimer: Informational research tool only; does not constitute legal advice. MIT License. Includes AILA 2019 attribution (CC BY 4.0).
          </p>
        </div>
        <div className="flex items-center gap-4">
          <a
            href="https://github.com/Ruchirachowdary1836/NyayaAI"
            target="_blank"
            rel="noreferrer"
            className="underline hover:text-amber-500"
          >
            GitHub Repository
          </a>
          <Link href="/chat" className="underline hover:text-amber-500">
            Launch App
          </Link>
        </div>
      </footer>
    </div>
  );
}
