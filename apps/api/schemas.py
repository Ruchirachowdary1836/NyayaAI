"""Pydantic request schemas for NyayaAI FastAPI v2."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    email: str = Field(default="", max_length=160)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    username: str
    password: str


class ChatRequest(BaseModel):
    query: str = Field(min_length=2, max_length=4000)
    language: str | None = Field(default=None, description="en | hi | te")
    agent_role: str | None = Field(default=None)
    session_id: str | None = Field(default=None)
    jurisdiction: str | None = None
    act: str | None = None
    doc_type: str | None = None
    year_from: int | None = None
    year_to: int | None = None


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int | None = Field(default=None, ge=1, le=50)
    k: int | None = Field(default=None, ge=1, le=50)
    page: int = Field(default=1, ge=1)
    mode: str | None = Field(default=None)
    retriever: str | None = Field(default=None)
    jurisdiction: str | None = None
    court: str | None = None
    act: str | None = None
    doc_type: str | None = None
    document_type: str | None = None
    year_from: int | None = None
    year_to: int | None = None
    group_by_document: bool = False
    sort: str = "relevance"


class VerifyRequest(BaseModel):
    answer: str = Field(min_length=5)
    query: str = Field(default="")


class DraftRequest(BaseModel):
    template_type: str = Field(default="fir")
    fields: dict[str, Any] = Field(default_factory=dict)


class DraftExportRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    content: str = Field(min_length=10)
    format: str = Field(default="docx", pattern="^(docx|pdf)$")


class TranslateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=6000)
    source_lang: str | None = None
    target_lang: str = Field(default="en")


class MatterRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    category: str = Field(default="Research")
    notes: str = ""
    citations: list[str] = Field(default_factory=list)


class FeedbackRequest(BaseModel):
    query: str
    answer_excerpt: str = ""
    rating: str = Field(pattern="^(up|down)$")
    comment: str = ""


class LimitationRequest(BaseModel):
    matter_type: str
    cause_of_action_date: str | None = None


class CourtFeeRequest(BaseModel):
    claim_amount_inr: float = Field(ge=0)
    forum: str = "civil_court"
    state: str = "Delhi"
