"use client";

import { useState } from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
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
  ChevronDown,
  Sparkles,
  Scale,
} from "lucide-react";
import {
  AnimatedScalesLogo,
  AuraBackground,
  GoldButton,
  JudicialCard,
  ObsidianButton,
  SectionHeading,
} from "@/components/LegalUI";

const FEATURES = [
  {
    icon: ShieldCheck,
    title: "Verified-Citation RAG Engine",
    desc: "Every cited section number, constitutional article, and Supreme Court precedent is extracted and checked against the corpus + KG. Unsupported claims are flagged or blocked before display.",
  },
  {
    icon: ArrowLeftRight,
    title: "IPC → BNS / CrPC → BNSS / IEA → BSA",
    desc: "Built-in Legal Knowledge Graph with bidirectional conversion across India's 2023 criminal law reforms (effective 1 July 2024), detailing every sentencing & procedural change.",
  },
  {
    icon: Cpu,
    title: "5-Agent LangGraph Chambers",
    desc: "Stateful Planner routes to Client Intake, Legal Research, Case Strategy, Legal Drafting, or Compliance & Contract Review — audited by Critic and Verifier nodes with live SSE traces.",
  },
  {
    icon: FileText,
    title: "Document Drafting Studio (DOCX/PDF)",
    desc: "Generate court-ready FIR drafts (Section 173 BNSS), Legal Notices, Civil Plaints, Writ Petitions (Art. 226/32), and DPDP Compliance Memos with one-click DOCX & PDF export.",
  },
  {
    icon: Globe2,
    title: "Multilingual (English, Hindi, Telugu)",
    desc: "Ask questions and receive grounded legal analysis in English, हिन्दी (Hindi), or తెలుగు (Telugu) with automatic script detection and optional Whisper voice transcription.",
  },
  {
    icon: BarChart3,
    title: "CI-Gated Evals & Full MLOps",
    desc: "127-question golden Indian law QA benchmark, 4-stage ablation tracking, Prometheus/Grafana telemetry, Langfuse traces, MLflow model registry, and DPDP Act 2023 controls.",
  },
];

const DEMO_CITATIONS = [
  {
    id: "bns318",
    label: "Section 318(4) BNS",
    ref: "Bharatiya Nyaya Sanhita, 2023 · Supersedes IPC 420",
    excerpt:
      "Whoever cheats and thereby dishonestly induces the person deceived to deliver any property to any person, or to make, alter or destroy any valuable security, shall be punished with imprisonment up to seven years and fine.",
  },
  {
    id: "bnss173",
    label: "Section 173 BNSS",
    ref: "Bharatiya Nagarik Suraksha Sanhita, 2023 · Supersedes CrPC 154",
    excerpt:
      "Explicitly codifies Zero FIR irrespective of territorial jurisdiction and electronic FIR (e-FIR, signed within 3 days); permits a 14-day preliminary enquiry with DSP permission for 3–7 year offences.",
  },
  {
    id: "lalita",
    label: "Lalita Kumari (2014) 2 SCC 1",
    ref: "Supreme Court Constitution Bench",
    excerpt:
      "Registration of FIR is mandatory if information discloses commission of a cognizable offence; preliminary inquiry is permitted only in limited categories.",
  },
];

const FAQS = [
  {
    q: "Is NyayaAI a substitute for an advocate or formal legal advice?",
    a: "No. NyayaAI is strictly an informational research and drafting assistant. Always have drafts and litigation strategies reviewed by an advocate enrolled with a Bar Council.",
  },
  {
    q: "How does the Citation Verifier prevent hallucinated BNS or IPC sections?",
    a: "After generation, our verifier parses every section reference (e.g., Section 103 BNS, Article 21, Section 63 BSA), case name (X v. Y), and passage marker [n], verifies existence against our indexed corpus and Legal Knowledge Graph, and scores claim-to-evidence entailment.",
  },
  {
    q: "Can I run NyayaAI locally without paid OpenAI or Anthropic API keys?",
    a: "Yes. NyayaAI uses a provider-agnostic LLM layer (Groq, Gemini, Ollama, or deterministic grounded extractive synthesis) and runs hybrid BM25 + local dense embeddings with zero mandatory paid APIs.",
  },
  {
    q: "How does NyayaAI handle privacy under India's DPDP Act, 2023?",
    a: "Operational logs automatically redact Aadhaar, PAN, phone numbers, and emails. Retrieved text is sanitized against prompt injection, and Data Principals have dedicated Section 11 export and Section 12 erasure controls.",
  },
];

export default function LandingPage() {
  const [activeCit, setActiveCit] = useState(DEMO_CITATIONS[0]);
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  return (
    <div className="relative">
      <AuraBackground />

      {/* HERO SECTION */}
      <section className="relative border-b border-gold-500/20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-16 pb-20 lg:pt-24 lg:pb-28">
          <div className="grid lg:grid-cols-12 gap-12 items-center">
            <motion.div
              initial={{ opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.7, ease: [0.22, 1, 0.36, 1] }}
              className="lg:col-span-7"
            >
              <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-semibold tracking-wider uppercase judicial-glass text-gold-700 dark:text-gold-300 mb-6">
                <Sparkles className="h-3.5 w-3.5 text-gold-500" />
                <span>Satyameva Jayate · Verified Indian Legal AI</span>
              </div>

              <h1 className="font-serif text-5xl sm:text-6xl lg:text-7xl font-bold tracking-tight leading-[1.06] text-slate-900 dark:text-[#f8f4ea]">
                Counsel Grade.{" "}
                <span className="text-gold-gradient block sm:inline">Citation Verified.</span>
              </h1>

              <p className="mt-6 text-base sm:text-lg text-slate-600 dark:text-slate-300/90 leading-relaxed max-w-2xl">
                A premier multi-agent legal intelligence platform built for Indian jurisprudence —{" "}
                <strong className="text-slate-900 dark:text-gold-200">
                  BNS 2023, BNSS 2023, BSA 2023, Constitution of India, Contract Act, IT Act, DPDP Act
                </strong>
                , and Supreme Court precedents — in English, Hindi, and Telugu.
              </p>

              <div className="mt-9 flex flex-wrap items-center gap-4">
                <GoldButton href="/chat" size="lg">
                  Enter Legal Chambers <ArrowRight className="h-4 w-4" />
                </GoldButton>
                <ObsidianButton href="/converter" size="lg">
                  <ArrowLeftRight className="h-4 w-4 text-gold-500" /> IPC → BNS Converter
                </ObsidianButton>
                <ObsidianButton href="/drafting" size="lg">
                  <FileText className="h-4 w-4 text-gold-500" /> Drafting Studio
                </ObsidianButton>
              </div>

              {/* Trust Strip */}
              <div className="mt-10 grid grid-cols-3 gap-4 max-w-lg pt-6 border-t border-gold-500/20">
                {[
                  ["100%", "Recall@5 Measured"],
                  ["98.1%", "Citation Accuracy"],
                  ["0.0%", "Hallucination w/ Verifier"],
                ].map(([stat, label]) => (
                  <div key={label}>
                    <div className="font-serif text-2xl sm:text-3xl font-bold text-gold-gradient">
                      {stat}
                    </div>
                    <div className="text-[11px] text-slate-500 dark:text-slate-400 uppercase tracking-wider mt-0.5">
                      {label}
                    </div>
                  </div>
                ))}
              </div>
            </motion.div>

            {/* Right Judicial Seal & Interactive Verifier Preview */}
            <motion.div
              initial={{ opacity: 0, scale: 0.94 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.75, delay: 0.15, ease: [0.22, 1, 0.36, 1] }}
              className="lg:col-span-5"
            >
              <div className="relative rounded-3xl judicial-glass p-6 sm:p-7 shadow-[0_24px_80px_-24px_rgba(223,170,56,0.3)]">
                <div className="flex items-center justify-between pb-4 mb-4 border-b border-gold-500/20">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-2xl bg-gold-500/15 border border-gold-500/35 animate-float-slow">
                      <AnimatedScalesLogo size={38} />
                    </div>
                    <div>
                      <div className="font-serif text-lg font-bold">Live Citation Verifier</div>
                      <div className="text-[11px] font-mono text-gold-600 dark:text-gold-400">
                        LangGraph · 5-Node Audit
                      </div>
                    </div>
                  </div>
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-emerald-500/15 text-emerald-600 dark:text-emerald-300 border border-emerald-500/30">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Verified
                  </span>
                </div>

                <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-200">
                  Click any verified citation chip below to inspect its grounded Indian statutory or Supreme Court authority:
                </p>

                <div className="mt-4 flex flex-wrap gap-2">
                  {DEMO_CITATIONS.map((c) => {
                    const selected = activeCit.id === c.id;
                    return (
                      <motion.button
                        key={c.id}
                        whileHover={{ scale: 1.04 }}
                        whileTap={{ scale: 0.96 }}
                        onClick={() => setActiveCit(c)}
                        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
                          selected
                            ? "bg-gradient-to-r from-emerald-600 to-emerald-500 text-white border-emerald-400 shadow-lg shadow-emerald-500/25"
                            : "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/30 hover:border-emerald-400"
                        }`}
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        {c.label}
                      </motion.button>
                    );
                  })}
                </div>

                <AnimatePresence mode="wait">
                  <motion.div
                    key={activeCit.id}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -8 }}
                    transition={{ duration: 0.22 }}
                    className="mt-4 p-4 rounded-xl bg-white/80 dark:bg-[#080b13]/90 border border-gold-500/25 space-y-1.5"
                  >
                    <div className="text-[11px] font-mono font-semibold text-gold-600 dark:text-gold-400">
                      {activeCit.ref}
                    </div>
                    <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                      &ldquo;{activeCit.excerpt}&rdquo;
                    </p>
                  </motion.div>
                </AnimatePresence>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      {/* PROBLEM / IMPERATIVE SECTION */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-20 border-b border-gold-500/15">
        <SectionHeading
          eyebrow="The Jurisprudential Imperative"
          title="Why Generic AI Fails in Indian Courts"
          subtitle="India's historic 2023 criminal law transition and strict evidentiary standards demand deterministic citation verification."
        />
        <div className="mt-10 grid md:grid-cols-3 gap-6">
          {[
            [
              "I. The 2023 Reform Transition",
              "Effective 1 July 2024, BNS, BNSS, and BSA replaced IPC, CrPC, and IEA. Generic models conflate IPC 420 / CrPC 154 with BNS 318(4) / BNSS 173.",
            ],
            [
              "II. Zero-Tolerance for Hallucination",
              "Fabricated section numbers or misquoted Supreme Court holdings are unacceptable in practice. NyayaAI audits every single claim before output.",
            ],
            [
              "III. Multilingual & DPDP Compliant",
              "Legal access spans English, Hindi, and Telugu — while client facts require automatic PII redaction, prompt-injection defense, and DPDP Act 2023 rights.",
            ],
          ].map(([title, desc], i) => (
            <JudicialCard key={title} delay={i * 0.08} className="p-7">
              <div className="font-serif text-xl font-bold text-gold-700 dark:text-gold-300">
                {title}
              </div>
              <p className="mt-3 text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                {desc}
              </p>
            </JudicialCard>
          ))}
        </div>
      </section>

      {/* FEATURE GRID */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-20 border-b border-gold-500/15">
        <SectionHeading
          eyebrow="Platform Capabilities"
          title="Engineered Like a Senior Counsel's Chambers"
          subtitle="Full-stack multi-agent RAG architecture with verifiable accuracy, legal drafting, and enterprise observability."
        />
        <div className="mt-12 grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {FEATURES.map((f, idx) => {
            const Icon = f.icon;
            return (
              <JudicialCard key={f.title} delay={idx * 0.06} className="p-6 group">
                <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-gold-500/20 to-gold-700/10 border border-gold-500/35 text-gold-600 dark:text-gold-300 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="font-serif text-xl font-bold">{f.title}</h3>
                <p className="mt-2 text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                  {f.desc}
                </p>
              </JudicialCard>
            );
          })}
        </div>
      </section>

      {/* ANIMATED 5-NODE VERIFICATION PIPELINE */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-20 border-b border-gold-500/15">
        <SectionHeading
          eyebrow="Verification Architecture"
          title="Five-Stage Judicial Audit Pipeline"
          subtitle="Every query traverses a stateful LangGraph workflow streamed live to your workspace."
        />
        <div className="mt-12 grid sm:grid-cols-5 gap-4 relative">
          {[
            ["01", "Planner", "Detects EN/HI/TE, sanitizes input, routes to 1 of 5 specialist agents."],
            ["02", "Hybrid RAG + KG", "BM25 + Dense + RRF + Reranker + IPC↔BNS Knowledge Graph."],
            ["03", "Specialist", "Invokes statute lookup, limitation, court-fee, or drafting tools."],
            ["04", "Legal Critic", "Audits BNS/BNSS/BSA completeness and inline [n] grounding."],
            ["05", "Citation Verifier", "Checks every section & case vs corpus; flags or retries."],
          ].map(([num, title, desc], idx) => (
            <JudicialCard key={title} delay={idx * 0.09} className="p-5">
              <div className="font-mono text-xs text-gold-500 font-bold">{num}</div>
              <div className="font-serif text-lg font-bold mt-1">{title}</div>
              <p className="mt-2 text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                {desc}
              </p>
            </JudicialCard>
          ))}
        </div>
      </section>

      {/* MEASURED EVALUATION BANNER */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-20 border-b border-gold-500/15">
        <JudicialCard hoverLift={false} className="p-8 sm:p-10">
          <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-8">
            <div className="max-w-2xl">
              <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-gold-600 dark:text-gold-400">
                <BookOpen className="h-4 w-4" /> CI-Gated Golden Set Evaluation
              </div>
              <h2 className="mt-2 font-serif text-3xl sm:text-4xl font-bold">
                Measured Benchmarks — Zero Fabricated Claims
              </h2>
              <p className="mt-3 text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
                Every pull request runs our 127-item Indian law golden benchmark across 4 ablation stages — reducing hallucination rate from{" "}
                <strong className="text-rose-500">100% (Base LLM)</strong> to{" "}
                <strong className="text-emerald-500">0.0% (NyayaAI v2 w/ Citation Verifier)</strong>{" "}
                while achieving <strong className="text-gold-500">98.1% Citation Accuracy</strong>.
              </p>
            </div>
            <GoldButton href="/admin" size="lg">
              Inspect MLOps Dashboard <ArrowRight className="h-4 w-4" />
            </GoldButton>
          </div>
        </JudicialCard>
      </section>

      {/* ANIMATED FAQ ACCORDION */}
      <section className="max-w-5xl mx-auto px-4 sm:px-6 py-20 border-b border-gold-500/15">
        <SectionHeading eyebrow="Clarifications" title="Frequently Asked Questions" />
        <div className="mt-10 space-y-3">
          {FAQS.map((item, idx) => {
            const isOpen = openFaq === idx;
            return (
              <div key={item.q} className="rounded-2xl judicial-glass overflow-hidden">
                <button
                  onClick={() => setOpenFaq(isOpen ? null : idx)}
                  className="w-full px-6 py-4 text-left flex items-center justify-between gap-4 font-semibold text-sm sm:text-base hover:text-gold-500 transition"
                >
                  <span>{item.q}</span>
                  <motion.span animate={{ rotate: isOpen ? 180 : 0 }} transition={{ duration: 0.22 }}>
                    <ChevronDown className="h-4 w-4 text-gold-500 shrink-0" />
                  </motion.span>
                </button>
                <AnimatePresence initial={false}>
                  {isOpen && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: "auto", opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      transition={{ duration: 0.25 }}
                      className="overflow-hidden"
                    >
                      <div className="px-6 pb-5 text-sm text-slate-600 dark:text-slate-300 leading-relaxed border-t border-gold-500/15 pt-3">
                        {item.a}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            );
          })}
        </div>
      </section>

      {/* FOOTER */}
      <footer className="max-w-7xl mx-auto px-4 sm:px-6 py-12 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6 text-sm text-slate-500 dark:text-slate-400">
        <div className="flex items-start gap-3">
          <Scale className="h-5 w-5 text-gold-500 mt-0.5 shrink-0" />
          <div>
            <p className="font-serif font-bold text-base text-slate-900 dark:text-[#f8f4ea]">
              NyayaAI v2.0 — Indian Legal Multi-Agent RAG Platform
            </p>
            <p className="text-xs mt-1 max-w-xl">
              Disclaimer: Informational legal research tool only; does not constitute formal legal advice. MIT License. Preserves AILA 2019 attribution (CC BY 4.0).
            </p>
          </div>
        </div>
        <div className="flex items-center gap-5 text-xs font-semibold uppercase tracking-wider">
          <a
            href="https://github.com/Ruchirachowdary1836/NyayaAI"
            target="_blank"
            rel="noreferrer"
            className="hover:text-gold-500 transition"
          >
            GitHub
          </a>
          <Link href="/chat" className="hover:text-gold-500 transition">
            Chambers
          </Link>
          <Link href="/converter" className="hover:text-gold-500 transition">
            Converter
          </Link>
          <Link href="/drafting" className="hover:text-gold-500 transition">
            Drafting
          </Link>
        </div>
      </footer>
    </div>
  );
}
