"""Flagship Indian Legal Intelligence API Endpoints (/api/v1/flagship/*)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, File, Form, Response, UploadFile
from packages.agents.bail_matrix import predict_bail_and_sentencing
from packages.agents.bundle_analyzer import analyze_case_bundle
from packages.agents.redliner import export_redlined_docx, extract_contract_text, redline_contract
from packages.legal_kg.ecourts import lookup_ecourts_cnr
from packages.legal_kg.gazette import list_gazette_diffs
from packages.legal_kg.precedents import check_cited_precedents, list_precedent_graph
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/flagship", tags=["flagship"])


class RedlineTextRequest(BaseModel):
    title: str = Field(default="Indian Agreement")
    text: str = Field(min_length=15)


class BailPredictRequest(BaseModel):
    sections: list[str] = Field(min_length=1)
    facts: str = Field(default="")
    first_time_offender: bool = True


class BundleDocItem(BaseModel):
    name: str
    text: str


class BundleAnalyzeRequest(BaseModel):
    documents: list[BundleDocItem] = Field(min_length=1)


class PrecedentCheckRequest(BaseModel):
    text: str = Field(min_length=5)


@router.post("/redline")
def redline_text(payload: RedlineTextRequest) -> dict[str, Any]:
    return redline_contract(payload.text, payload.title)


@router.post("/redline/upload")
async def redline_upload(
    file: UploadFile = File(...),
    title: str = Form(default="Uploaded Agreement"),
) -> dict[str, Any]:
    raw = await file.read()
    text = extract_contract_text(file.filename or "contract.txt", raw)
    return redline_contract(text, title or (file.filename or "Agreement"))


@router.post("/redline/export-docx")
def redline_export_docx(payload: RedlineTextRequest) -> Response:
    report = redline_contract(payload.text, payload.title)
    data = export_redlined_docx(report, payload.text)
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in payload.title)[:48] or "redline"
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{safe}_redlined.docx"'},
    )


@router.post("/bail-predict")
def bail_predict(payload: BailPredictRequest) -> dict[str, Any]:
    return predict_bail_and_sentencing(payload.sections, payload.facts, payload.first_time_offender)


@router.post("/bundle-analyze")
def bundle_analyze(payload: BundleAnalyzeRequest) -> dict[str, Any]:
    return analyze_case_bundle([d.model_dump() for d in payload.documents])


@router.get("/ecourts/{cnr}")
async def ecourts_cnr(cnr: str) -> dict[str, Any]:
    return await lookup_ecourts_cnr(cnr)


@router.get("/precedents")
def precedents_graph() -> dict[str, Any]:
    items = list_precedent_graph()
    return {"count": len(items), "precedents": items}


@router.post("/precedents/check")
def precedents_check(payload: PrecedentCheckRequest) -> dict[str, Any]:
    return check_cited_precedents(payload.text)


@router.get("/gazette/diffs")
def gazette_diffs() -> dict[str, Any]:
    diffs = list_gazette_diffs()
    return {"count": len(diffs), "diffs": diffs}
