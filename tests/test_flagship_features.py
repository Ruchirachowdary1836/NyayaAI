"""Tests for flagship Indian legal features: Redliner, Bail Matrix, Bundle Analyzer, eCourts CNR, Overruled Precedents, Gazette Diffs, and 7-language detection."""

from __future__ import annotations

from pathlib import Path

from apps.api.main import create_app
from fastapi.testclient import TestClient
from packages.agents.multilingual import detect_language


def test_flagship_endpoints_and_multilingual(tmp_path: Path):
    client = TestClient(create_app(f"sqlite:///{(tmp_path / 'flagship.db').as_posix()}"))

    # 1. Contract Redliner + DOCX export
    contract = (
        "1. Non-Compete: Employee shall not join any competitor for 2 years after termination.\n\n"
        "2. Penalty: Unconditional penalty of ten times entire salary.\n\n"
        "3. Arbitration: Sole arbitrator appointed by the Company."
    )
    red = client.post("/api/v1/flagship/redline", json={"title": "Emp Agreement", "text": contract})
    assert red.status_code == 200
    rdata = red.json()
    assert rdata["summary"]["high"] >= 3
    docx_res = client.post("/api/v1/flagship/redline/export-docx", json={"title": "Emp Agreement", "text": contract})
    assert docx_res.status_code == 200 and docx_res.content[:2] == b"PK"

    # 2. Bail & Sentencing Predictor
    bail = client.post("/api/v1/flagship/bail-predict", json={"sections": ["IPC 420", "BNS 85"], "facts": "false complaint"})
    assert bail.status_code == 200
    bdata = bail.json()
    assert bdata["found"] is True
    assert bdata["overall_classification"]["arnesh_kumar_bnss35_applies"] is True

    # 3. Multi-Document Bundle Analyzer
    bundle = client.post(
        "/api/v1/flagship/bundle-analyze",
        json={
            "documents": [
                {"name": "FIR.pdf", "text": "Dated 10-08-2025: Cheating of Rs. 5,00,000 under IPC 420. Accused was present at the spot."},
                {"name": "CS.pdf", "text": "Dated 22-09-2025: Amount Rs. 9,00,000. Cites Shafhi Mohammad. Accused was out of station on alibi."},
            ]
        },
    )
    assert bundle.status_code == 200
    b_res = bundle.json()
    assert len(b_res["contradictions"]) >= 2
    assert b_res["precedent_audit"]["overruled_count"] >= 1

    # 4. eCourts CNR Lookup
    cnr_ok = client.get("/api/v1/flagship/ecourts/DLCT010012342024")
    assert cnr_ok.status_code == 200 and cnr_ok.json()["valid"] is True and cnr_ok.json()["state"] == "Delhi"
    cnr_bad = client.get("/api/v1/flagship/ecourts/INVALID")
    assert cnr_bad.status_code == 200 and cnr_bad.json()["valid"] is False

    # 5. Overruled Precedent Guard & Gazette Diffs
    prec = client.post("/api/v1/flagship/precedents/check", json={"text": "Citing ADM Jabalpur v. Shivkant Shukla."})
    assert prec.status_code == 200 and prec.json()["overruled_count"] == 1
    diffs = client.get("/api/v1/flagship/gazette/diffs")
    assert diffs.status_code == 200 and diffs.json()["count"] >= 5

    # 6. 7-Language Detection
    assert detect_language("கொலை பிரிவு 103") == "ta"
    assert detect_language("ಕೊಲೆ ಕಲಂ 103") == "kn"
    assert detect_language("খুন ধারা 103") == "bn"
    assert detect_language("कलम 103 खून गुन्हा") == "mr"
