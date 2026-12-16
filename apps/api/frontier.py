"""FastAPI Router for NyayaAI Frontier Indian Legal Features (/api/v1/frontier/*)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, File, Form, Query, Response, UploadFile
from packages.agents.drafting import export_draft_docx, export_draft_pdf
from packages.agents.frontier import (
    audit_court_filing,
    export_firewall_certificate_pdf,
    export_fixed_filing_docx,
    generate_bsa63_certificate,
    get_interactive_kg_data,
    route_filing_forum,
    run_moot_court,
    run_statutory_counterfactual,
)
from packages.agents.redliner import extract_contract_text
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/frontier", tags=["frontier"])


class MootCourtRequest(BaseModel):
    draft_text: str = Field(min_length=20)
    filing_type: str = Field(default="Writ Petition")
    forum: str = Field(default="High Court")


class CounterfactualRequest(BaseModel):
    offence_date: str = Field(description="ISO date YYYY-MM-DD")
    sections: list[str] = Field(min_length=1)
    facts: str = Field(default="")


class FirewallAuditRequest(BaseModel):
    title: str = Field(default="Court Filing")
    text: str = Field(min_length=15)


class BSA63Request(BaseModel):
    custodian_name: str = Field(default="")
    designation: str = Field(default="Owner / Lawful Custodian of Device")
    device_description: str = Field(default="")
    filename: str = Field(default="evidence.pdf")
    file_size_bytes: int = Field(default=0, ge=0)
    sha256_hash: str = Field(min_length=16)
    case_title: str = Field(default="")
    expert_name: str = Field(default="")
    format: str = Field(default="pdf", pattern="^(pdf|docx)$")


class ForumRouterRequest(BaseModel):
    dispute_type: str = Field(default="consumer")
    claim_amount_inr: float = Field(default=500_000, ge=0)
    state: str = Field(default="Delhi")
    city: str = Field(default="New Delhi")
    cause_of_action_date: str | None = None


@router.post("/moot-court")
def moot_court(payload: MootCourtRequest) -> dict[str, Any]:
    return run_moot_court(payload.draft_text, payload.filing_type, payload.forum)


@router.post("/counterfactual")
def counterfactual(payload: CounterfactualRequest) -> dict[str, Any]:
    return run_statutory_counterfactual(payload.offence_date, payload.sections, payload.facts)


@router.post("/firewall/audit")
def firewall_audit(payload: FirewallAuditRequest) -> dict[str, Any]:
    return audit_court_filing(payload.text, payload.title)


@router.post("/firewall/upload")
async def firewall_upload(
    file: UploadFile = File(...),
    title: str = Form(default="Uploaded Filing"),
) -> dict[str, Any]:
    raw = await file.read()
    text = extract_contract_text(file.filename or "filing.txt", raw)
    return audit_court_filing(text, title or (file.filename or "Court Filing"))


@router.post("/firewall/certificate-pdf")
def firewall_cert_pdf(payload: FirewallAuditRequest) -> Response:
    audit = audit_court_filing(payload.text, payload.title)
    pdf_bytes = export_firewall_certificate_pdf(audit)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{audit["audit_id"]}_certificate.pdf"'},
    )


@router.post("/firewall/fixed-docx")
def firewall_fixed_docx(payload: FirewallAuditRequest) -> Response:
    audit = audit_court_filing(payload.text, payload.title)
    docx_bytes = export_fixed_filing_docx(audit)
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{audit["audit_id"]}_fixed.docx"'},
    )


@router.get("/kg-explorer")
def kg_explorer(
    act: str | None = Query(default=None),
    court: str | None = Query(default=None),
    min_year: int | None = Query(default=None),
) -> dict[str, Any]:
    return get_interactive_kg_data(act_filter=act, court_filter=court, min_year=min_year)


@router.post("/bsa63/certificate")
def bsa63_certificate(payload: BSA63Request) -> dict[str, str]:
    return generate_bsa63_certificate(payload.model_dump())


@router.post("/bsa63/export")
def bsa63_export(payload: BSA63Request) -> Response:
    cert = generate_bsa63_certificate(payload.model_dump())
    if payload.format == "docx":
        data = export_draft_docx(cert["title"], cert["content"])
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": 'attachment; filename="BSA_Section_63_4_Certificate.docx"'},
        )
    data = export_draft_pdf(cert["title"], cert["content"])
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="BSA_Section_63_4_Certificate.pdf"'},
    )


@router.post("/forum-router")
def forum_router(payload: ForumRouterRequest) -> dict[str, Any]:
    return route_filing_forum(
        payload.dispute_type,
        payload.claim_amount_inr,
        payload.state,
        payload.city,
        payload.cause_of_action_date,
    )
