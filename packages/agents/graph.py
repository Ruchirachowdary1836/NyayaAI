"""Stateful LangGraph Multi-Agent Orchestrator for NyayaAI.

Architecture:
    planner -> retriever -> specialist (5 roles) -> critic -> verifier
                               ^                                 |
                               +---- bounded retry loop ---------+

Specialist Roles (preserved & upgraded):
1. client_intake      — Fact structuring, issue spotting, limitation & forum intake
2. legal_research     — Hybrid RAG + KG + BNS/BNSS/BSA + SC/HC precedent synthesis
3. case_strategy      — Litigation roadmap, bail/quashing/remedies, limitation & court fees
4. legal_drafting     — FIR, legal notice, plaint, writ petition, compliance memo drafting
5. compliance_review  — Indian Contract Act & DPDP Act 2023 / IT Act clause & risk review
"""

from __future__ import annotations

import re
import time
from collections.abc import AsyncIterator
from typing import Any, Literal, TypedDict

from langgraph.graph import END, StateGraph

from packages.agents.drafting import render_draft_template
from packages.agents.llm import LLMClient
from packages.agents.multilingual import detect_language, get_disclaimer, translate_text
from packages.agents.tools import (
    court_fee_estimator,
    law_converter_tool,
    limitation_period_calculator,
)
from packages.rag.retriever import (
    HybridLegalRetriever,
    RetrievalFilters,
    RetrievedPassage,
    get_default_retriever,
)
from packages.rag.sanitizer import sanitize_user_input
from packages.rag.verifier import CitationVerifier, VerificationReport

SPECIALIST_ROLES: dict[str, str] = {
    "client_intake": "Client Intake Agent",
    "legal_research": "Legal Research Agent",
    "case_strategy": "Case Strategy Agent",
    "legal_drafting": "Legal Drafting Agent",
    "compliance_review": "Compliance & Contract Review Agent",
}


class AgentState(TypedDict, total=False):
    query: str
    english_query: str
    language: str
    target_language: str
    selected_agent: str
    filters: dict[str, Any]
    retrieved: list[RetrievedPassage]
    kg_mappings: list[dict[str, Any]]
    tool_outputs: dict[str, Any]
    draft_answer: str
    critic_feedback: str
    verification: VerificationReport
    retry_count: int
    max_retries: int
    trace: list[dict[str, Any]]
    provider: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float
    final_answer: str


def route_specialist(query: str, explicit_role: str | None = None) -> str:
    """Route a user query to one of the 5 specialist Indian-law agents."""
    if explicit_role and explicit_role in SPECIALIST_ROLES:
        return explicit_role
    q = query.lower()
    if re.search(r"\b(draft|write an fir|legal notice|plaint|writ petition|template)\b", q):
        return "legal_drafting"
    if any(k in q for k in ("contract", "nda", "non-compete", "dpdp", "data protection", "privacy policy", "compliance", "clause", "intermediary", "section 27")):
        return "compliance_review"
    if any(k in q for k in ("strategy", "what should i do", "remedy", "limitation", "court fee", "anticipatory bail", "quash", "quashing", "how to file", "steps to")):
        return "case_strategy"
    if any(k in q for k in ("intake", "my situation", "happened to me", "i was cheated", "my employer", "my landlord", "evaluate my case")):
        return "client_intake"
    return "legal_research"


def _build_grounded_fallback(
    role: str,
    query: str,
    passages: list[RetrievedPassage],
    kg_mappings: list[dict[str, Any]],
    tool_outputs: dict[str, Any],
) -> str:
    """Synthesize a strictly cited, corpus-grounded answer when no external LLM key is active."""
    if not passages and not kg_mappings:
        return (
            "No matching statutory section or precedent was found in the current verified Indian law corpus "
            "for this query. Please refine your query with the relevant Act, section, or legal issue."
        )

    lines: list[str] = []
    if role == "legal_drafting" and "draft" in tool_outputs:
        draft = tool_outputs["draft"]
        lines.append(f"Prepared {draft['title']} based on verified Indian statutory provisions.")
        for idx, p in enumerate(passages[:2], start=1):
            lines.append(f"Under {p.chunk.canonical_ref} [{idx}], {p.chunk.text}")
        return " ".join(lines)

    for idx, p in enumerate(passages[:3], start=1):
        lines.append(f"Under {p.chunk.canonical_ref} [{idx}], {p.chunk.text}")

    if kg_mappings:
        top = kg_mappings[0]
        lines.append(
            f"Under India's 2023 criminal law reforms (effective 1 July 2024), "
            f"{top['old_act']} Section {top['old_section']} corresponds to "
            f"{top['new_act']} Section {top['new_section']} ({top['subject']}): {top['key_changes']}"
        )

    if "limitation" in tool_outputs:
        lim = tool_outputs["limitation"]
        lines.append(
            f"Statutory limitation period for {lim['matter_type'].replace('_', ' ')} is "
            f"{lim['limitation_period']} under {lim['authority']}."
        )

    if "court_fee" in tool_outputs:
        cf = tool_outputs["court_fee"]
        lines.append(
            f"Estimated filing fee before {cf['forum']} is Rs. {cf['estimated_fee_inr']} ({cf['basis']})."
        )

    return " ".join(lines)


class NyayaAgentGraph:
    """Stateful LangGraph multi-agent legal assistant with verified citations."""

    def __init__(
        self,
        retriever: HybridLegalRetriever | None = None,
        llm: LLMClient | None = None,
        max_retries: int = 1,
        block_unsupported: bool = False,
    ) -> None:
        self.retriever = retriever or get_default_retriever()
        self.llm = llm or LLMClient()
        self.max_retries = max_retries
        self.verifier = CitationVerifier(self.retriever.chunks, block_unsupported=block_unsupported)
        self._graph = self._compile()

    def _compile(self):
        workflow: StateGraph = StateGraph(AgentState)
        workflow.add_node("planner", self._planner_node)
        workflow.add_node("retriever", self._retriever_node)
        workflow.add_node("specialist", self._specialist_node)
        workflow.add_node("critic", self._critic_node)
        workflow.add_node("verifier", self._verifier_node)

        workflow.set_entry_point("planner")
        workflow.add_edge("planner", "retriever")
        workflow.add_edge("retriever", "specialist")
        workflow.add_edge("specialist", "critic")
        workflow.add_edge("critic", "verifier")
        workflow.add_conditional_edges(
            "verifier",
            self._should_retry,
            {"retry": "specialist", "done": END},
        )
        return workflow.compile()

    async def _planner_node(self, state: AgentState) -> AgentState:
        started = time.perf_counter()
        clean_q = sanitize_user_input(state["query"])
        detected = state.get("language") or detect_language(clean_q)
        target_lang = state.get("target_language") or detected
        english_q = (
            await translate_text(clean_q, detected, "en", llm=self.llm)
            if detected != "en"
            else clean_q
        )
        role = route_specialist(english_q, state.get("selected_agent"))
        trace = list(state.get("trace", []))
        trace.append(
            {
                "node": "planner",
                "agent": "Orchestrator",
                "status": "completed",
                "detail": f"Detected language={detected}; routed to {SPECIALIST_ROLES[role]}",
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            }
        )
        return {
            **state,
            "query": clean_q,
            "english_query": english_q,
            "language": detected,
            "target_language": target_lang,
            "selected_agent": role,
            "retry_count": state.get("retry_count", 0),
            "max_retries": state.get("max_retries", self.max_retries),
            "trace": trace,
        }

    async def _retriever_node(self, state: AgentState) -> AgentState:
        started = time.perf_counter()
        raw_filters = state.get("filters") or {}
        r_filters = (
            RetrievalFilters(
                jurisdiction=raw_filters.get("jurisdiction"),
                act=raw_filters.get("act"),
                doc_type=raw_filters.get("doc_type"),
                year_from=raw_filters.get("year_from"),
                year_to=raw_filters.get("year_to"),
            )
            if raw_filters
            else None
        )
        english_q = state["english_query"]
        kg_mappings = law_converter_tool(english_q)
        # Enrich search query with mapped BNS/BNSS/BSA section if user asked using old IPC/CrPC/IEA section
        enriched_q = english_q
        if kg_mappings:
            top = kg_mappings[0]
            enriched_q = f"{english_q} {top['new_act']} {top['new_section']} {top['subject']}"

        passages = self.retriever.search(enriched_q, top_k=5, mode="hybrid_rerank", filters=r_filters)
        trace = list(state.get("trace", []))
        trace.append(
            {
                "node": "retriever",
                "agent": "Hybrid RAG + Legal KG",
                "status": "completed",
                "detail": f"Retrieved {len(passages)} reranked passages and {len(kg_mappings)} KG mappings",
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            }
        )
        return {
            **state,
            "retrieved": passages,
            "kg_mappings": kg_mappings[:5],
            "trace": trace,
        }

    async def _specialist_node(self, state: AgentState) -> AgentState:
        started = time.perf_counter()
        role = state["selected_agent"]
        english_q = state["english_query"]
        passages = state.get("retrieved", [])
        kg_mappings = state.get("kg_mappings", [])
        tool_outputs: dict[str, Any] = dict(state.get("tool_outputs", {}))

        # Invoke domain tools when relevant
        q_low = english_q.lower()
        if any(k in q_low for k in ("limitation", "deadline", "time limit", "time barred")):
            matter = "consumer_complaint" if "consumer" in q_low else "breach_of_contract"
            if "cheque" in q_low:
                matter = "cheque_bounce_complaint"
            elif "property" in q_low:
                matter = "immovable_property"
            tool_outputs["limitation"] = limitation_period_calculator(matter)

        if any(k in q_low for k in ("court fee", "filing fee")):
            amt_match = re.search(r"(\d[\d,]{2,})", english_q)
            amount = float(amt_match.group(1).replace(",", "")) if amt_match else 500_000.0
            forum = "consumer" if "consumer" in q_low else ("writ" if "writ" in q_low else "civil_court")
            tool_outputs["court_fee"] = court_fee_estimator(amount, forum=forum)

        if role == "legal_drafting":
            ttype = "fir" if "fir" in q_low else (
                "legal_notice" if "notice" in q_low else (
                    "writ_petition" if "writ" in q_low else (
                        "plaint" if "plaint" in q_low else "compliance_memo"
                    )
                )
            )
            cited_secs = ", ".join(p.chunk.canonical_ref for p in passages[:3]) or "Section 173 BNSS, 2023"
            tool_outputs["draft"] = render_draft_template(
                ttype,
                {"facts": english_q, "sections": cited_secs},
            )

        evidence_block = "\n\n".join(
            f"[{idx}] {p.chunk.canonical_ref} ({p.chunk.act}, {p.chunk.jurisdiction}): {p.sanitized_text or p.chunk.text}"
            for idx, p in enumerate(passages[:5], start=1)
        )
        critic_note = state.get("critic_feedback", "")
        system_prompt = (
            f"You are NyayaAI's {SPECIALIST_ROLES[role]} specializing in Indian law (BNS 2023, BNSS 2023, "
            "BSA 2023, Constitution of India, Indian Contract Act 1872, IT Act 2000, DPDP Act 2023, Consumer Protection Act 2019). "
            "Answer ONLY using the provided verified statutory passages and judgments. "
            "Cite every legal proposition with exact section/article numbers and passage markers like [1]. "
            "When a repealed IPC/CrPC/IEA section is mentioned, always state its corresponding BNS/BNSS/BSA 2023 section. "
            "Never fabricate section numbers or case names."
        )
        user_prompt = (
            f"User Question: {english_q}\n\n"
            f"Verified Legal Evidence:\n{evidence_block}\n\n"
            + (f"KG Mappings: {kg_mappings[:3]}\n\n" if kg_mappings else "")
            + (f"Tool Outputs: {tool_outputs}\n\n" if tool_outputs else "")
            + (f"Correction required from Verifier/Critic: {critic_note}\n" if critic_note else "")
        )

        fallback_text = _build_grounded_fallback(role, english_q, passages, kg_mappings, tool_outputs)
        llm_resp = await self.llm.generate(system_prompt, user_prompt, fallback_text=fallback_text)

        trace = list(state.get("trace", []))
        trace.append(
            {
                "node": "specialist",
                "agent": SPECIALIST_ROLES[role],
                "status": "completed",
                "detail": f"Generated response via {llm_resp.provider}/{llm_resp.model} (attempt {state.get('retry_count', 0) + 1})",
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            }
        )
        return {
            **state,
            "tool_outputs": tool_outputs,
            "draft_answer": llm_resp.text,
            "provider": llm_resp.provider,
            "model": llm_resp.model,
            "prompt_tokens": state.get("prompt_tokens", 0) + llm_resp.prompt_tokens,
            "completion_tokens": state.get("completion_tokens", 0) + llm_resp.completion_tokens,
            "cost_usd": round(state.get("cost_usd", 0.0) + llm_resp.estimated_cost_usd, 6),
            "trace": trace,
        }

    async def _critic_node(self, state: AgentState) -> AgentState:
        started = time.perf_counter()
        draft = state.get("draft_answer", "")
        notes: list[str] = []
        if re.search(r"(?i)\bIPC\b", draft) and not re.search(r"(?i)\bBNS\b", draft):
            notes.append("Draft cites IPC without stating the corresponding BNS 2023 section.")
        if re.search(r"(?i)\bCrPC\b", draft) and not re.search(r"(?i)\bBNSS\b", draft):
            notes.append("Draft cites CrPC without stating the corresponding BNSS 2023 section.")
        if not re.search(r"\[\d+\]", draft) and state.get("retrieved"):
            notes.append("Draft is missing inline passage markers [n].")

        feedback = "; ".join(notes) if notes else "Passed legal completeness and BNS/BNSS/BSA awareness check."
        trace = list(state.get("trace", []))
        trace.append(
            {
                "node": "critic",
                "agent": "Legal Critic",
                "status": "warning" if notes else "completed",
                "detail": feedback,
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            }
        )
        return {**state, "critic_feedback": feedback, "trace": trace}

    async def _verifier_node(self, state: AgentState) -> AgentState:
        started = time.perf_counter()
        draft = state.get("draft_answer", "")
        passages = state.get("retrieved", [])
        report = self.verifier.verify(draft, passages)
        retry_count = state.get("retry_count", 0)
        max_retries = state.get("max_retries", self.max_retries)

        needs_retry = (
            (report.overall_status == "blocked" or report.not_found_count > 0)
            and retry_count < max_retries
            and self.llm.is_remote_configured
        )

        final_en = report.verified_answer
        target_lang = state.get("target_language", "en")
        final_out = (
            await translate_text(final_en, "en", target_lang, llm=self.llm)
            if (not needs_retry and target_lang != "en")
            else final_en
        )
        disclaimer = get_disclaimer(target_lang)
        if not needs_retry and disclaimer not in final_out:
            final_out = f"{final_out}\n\n{disclaimer}"

        trace = list(state.get("trace", []))
        trace.append(
            {
                "node": "verifier",
                "agent": "Citation Verifier",
                "status": "retrying" if needs_retry else report.overall_status,
                "detail": (
                    f"status={report.overall_status} verified={report.verified_count} "
                    f"unsupported={report.unsupported_count} not_found={report.not_found_count} "
                    f"accuracy={report.citation_accuracy:.0%}"
                ),
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            }
        )
        return {
            **state,
            "verification": report,
            "retry_count": retry_count + (1 if needs_retry else 0),
            "critic_feedback": (
                f"Remove or fix unverified citations: {report.flagged_claims}"
                if needs_retry
                else state.get("critic_feedback", "")
            ),
            "final_answer": final_out,
            "trace": trace,
        }

    @staticmethod
    def _should_retry(state: AgentState) -> Literal["retry", "done"]:
        trace = state.get("trace", [])
        if trace and trace[-1].get("status") == "retrying":
            return "retry"
        return "done"

    async def run(
        self,
        query: str,
        *,
        language: str | None = None,
        agent_role: str | None = None,
        filters: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        initial: AgentState = {
            "query": query,
            "language": language or "",
            "target_language": language or "",
            "selected_agent": agent_role or "",
            "filters": filters or {},
            "retry_count": 0,
            "max_retries": self.max_retries,
            "trace": [],
        }
        result: AgentState = await self._graph.ainvoke(initial)
        total_ms = round((time.perf_counter() - started) * 1000, 2)
        report = result["verification"]
        return {
            "query": result["query"],
            "language": result["target_language"],
            "selected_agent": result["selected_agent"],
            "agent_label": SPECIALIST_ROLES.get(result["selected_agent"], result["selected_agent"]),
            "answer": result["final_answer"],
            "verification": report.to_dict(),
            "passages": [p.to_dict() for p in result.get("retrieved", [])],
            "kg_mappings": result.get("kg_mappings", []),
            "tool_outputs": result.get("tool_outputs", {}),
            "trace": result.get("trace", []),
            "provider": result.get("provider", "extractive"),
            "model": result.get("model", "grounded-extractive-v1"),
            "prompt_tokens": result.get("prompt_tokens", 0),
            "completion_tokens": result.get("completion_tokens", 0),
            "cost_usd": result.get("cost_usd", 0.0),
            "latency_ms": total_ms,
        }

    async def stream(
        self,
        query: str,
        *,
        language: str | None = None,
        agent_role: str | None = None,
        filters: dict[str, Any] | None = None,
    ) -> AsyncIterator[tuple[str, dict[str, Any]]]:
        """Yield SSE-friendly (event_name, payload) pairs for every LangGraph node step."""
        started = time.perf_counter()
        initial: AgentState = {
            "query": query,
            "language": language or "",
            "target_language": language or "",
            "selected_agent": agent_role or "",
            "filters": filters or {},
            "retry_count": 0,
            "max_retries": self.max_retries,
            "trace": [],
        }
        final_state: dict[str, Any] = dict(initial)
        async for chunk in self._graph.astream(initial, stream_mode="updates"):
            for node_name, node_state in chunk.items():
                final_state.update(node_state)
                trace = node_state.get("trace", [])
                if trace:
                    yield ("trace", trace[-1])
                if node_name == "retriever":
                    yield (
                        "passages",
                        {
                            "count": len(node_state.get("retrieved", [])),
                            "passages": [p.to_dict() for p in node_state.get("retrieved", [])],
                            "kg_mappings": node_state.get("kg_mappings", []),
                        },
                    )
        total_ms = round((time.perf_counter() - started) * 1000, 2)
        report: VerificationReport = final_state["verification"]
        # Stream answer tokens in clean chunks for responsive UI rendering
        answer_text: str = final_state["final_answer"]
        words = answer_text.split(" ")
        for i in range(0, len(words), 6):
            piece = " ".join(words[i : i + 6]) + (" " if i + 6 < len(words) else "")
            yield ("token", {"token": piece})

        yield (
            "complete",
            {
                "query": final_state["query"],
                "language": final_state["target_language"],
                "selected_agent": final_state["selected_agent"],
                "agent_label": SPECIALIST_ROLES.get(final_state["selected_agent"], final_state["selected_agent"]),
                "answer": answer_text,
                "verification": report.to_dict(),
                "passages": [p.to_dict() for p in final_state.get("retrieved", [])],
                "kg_mappings": final_state.get("kg_mappings", []),
                "tool_outputs": final_state.get("tool_outputs", {}),
                "trace": final_state.get("trace", []),
                "provider": final_state.get("provider", "extractive"),
                "model": final_state.get("model", "grounded-extractive-v1"),
                "prompt_tokens": final_state.get("prompt_tokens", 0),
                "completion_tokens": final_state.get("completion_tokens", 0),
                "cost_usd": final_state.get("cost_usd", 0.0),
                "latency_ms": total_ms,
            },
        )
