export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("nyayaai_token");
}

export function setToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token) window.localStorage.setItem("nyayaai_token", token);
  else window.localStorage.removeItem("nyayaai_token");
}

export function authHeaders(): Record<string, string> {
  const token = getToken();
  return token
    ? { "Content-Type": "application/json", Authorization: `Bearer ${token}` }
    : { "Content-Type": "application/json" };
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...authHeaders(),
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(body || `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export interface CitationItem {
  raw: string;
  kind: string;
  act: string;
  identifier: string;
  exists_in_corpus: boolean;
  matched_chunk_id: string | null;
  matched_ref: string;
  source_excerpt: string;
}

export interface ClaimVerification {
  claim: string;
  status: "verified" | "unsupported" | "not_found";
  confidence: number;
  citations: CitationItem[];
  evidence_snippet: string;
  source_chunk_id: string | null;
  reason: string;
}

export interface VerificationReport {
  overall_status: "verified" | "partially_verified" | "blocked";
  citation_accuracy: number;
  hallucination_rate: number;
  verified_count: number;
  unsupported_count: number;
  not_found_count: number;
  claims: ClaimVerification[];
  verified_answer: string;
  flagged_claims: string[];
}

export interface TraceStep {
  node: string;
  agent: string;
  status: string;
  detail: string;
  duration_ms: number;
}

export interface LawMapping {
  old_act: string;
  old_section: string;
  new_act: string;
  new_section: string;
  subject: string;
  summary: string;
  key_changes: string;
  effective_date: string;
}

export interface ChatResponse {
  query: string;
  language: string;
  selected_agent: string;
  agent_label: string;
  answer: string;
  verification: VerificationReport;
  passages: Array<{
    chunk_id: string;
    canonical_ref: string;
    act: string;
    chapter: string;
    section: string;
    title: string;
    jurisdiction: string;
    text: string;
    score: number;
    supersedes?: string;
  }>;
  kg_mappings: LawMapping[];
  tool_outputs: Record<string, unknown>;
  trace: TraceStep[];
  provider: string;
  model: string;
  latency_ms: number;
  cost_usd: number;
  session_id?: string;
}
