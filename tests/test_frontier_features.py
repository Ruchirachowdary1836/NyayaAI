"""Tests for all 6 NyayaAI Frontier features (/api/v1/frontier/*)."""

from __future__ import annotations

from pathlib import Path

from apps.api.main import create_app
from fastapi.testclient import TestClient


def test_all_six_frontier_features(tmp_path: Path):
    client = TestClient(create_app(f"sqlite:///{(tmp_path / 'frontier.db').as_posix()}"))

    # 1. Adversarial 3-Agent Moot Court
    moot = client.post(
        "/api/v1/frontier/moot-court",
        json={
            "draft_text": "Petitioner challenges order under Article 21 and CrPC 482 citing ADM Jabalpur v. Shivkant Shukla and WhatsApp chats.",
            "filing_type": "Writ Petition",
            "forum": "Delhi High Court",
        },
    )
    assert moot.status_code == 200
    mdata = moot.json()
    assert 0 <= mdata["admissibility_score"] <= 100
    assert mdata["opposing_counsel"]["attack_count"] >= 2
    assert len(mdata["the_bench"]["bench_questions"]) >= 3

    # 2. Statutory Counterfactual (Pre vs Post 1 July 2024)
    cf = client.post(
        "/api/v1/frontier/counterfactual",
        json={"offence_date": "2024-05-10", "sections": ["IPC 420", "CrPC 154"]},
    )
    assert cf.status_code == 200
    assert cf.json()["regime"] == "PRE_REFORM_TRANSITIONAL_IPC"
    assert "Article 20(1)" in cf.json()["article_20_1_note"]

    # 3. Citation Firewall + Signed PDF + Auto-Fixed DOCX
    fw_payload = {
        "title": "Test Petition",
        "text": "Under Section 482 CrPC and Section 420 IPC, citing Shafhi Mohammad v. State of Himachal Pradesh and Section 999 BNS.",
    }
    fw = client.post("/api/v1/frontier/firewall/audit", json=fw_payload)
    assert fw.status_code == 200
    fdata = fw.json()
    assert fdata["repealed_count"] >= 2
    assert fdata["overruled_count"] >= 1
    assert fdata["fabricated_count"] >= 1

    cert_pdf = client.post("/api/v1/frontier/firewall/certificate-pdf", json=fw_payload)
    assert cert_pdf.status_code == 200 and cert_pdf.content.startswith(b"%PDF")
    fixed_docx = client.post("/api/v1/frontier/firewall/fixed-docx", json=fw_payload)
    assert fixed_docx.status_code == 200 and fixed_docx.content[:2] == b"PK"

    # 4. Interactive KG Explorer
    kg = client.get("/api/v1/frontier/kg-explorer")
    assert kg.status_code == 200 and kg.json()["node_count"] >= 15

    # 5. Section 63(4) BSA Electronic Evidence Schedule Certificate (PDF & DOCX)
    bsa_payload = {
        "custodian_name": "A. Rao",
        "device_description": "iPhone 15",
        "filename": "chats.txt",
        "file_size_bytes": 1024,
        "sha256_hash": "a" * 64,
        "case_title": "FIR 12/2025",
        "format": "pdf",
    }
    bsa_cert = client.post("/api/v1/frontier/bsa63/certificate", json=bsa_payload)
    assert bsa_cert.status_code == 200 and "a" * 64 in bsa_cert.json()["content"]
    bsa_pdf = client.post("/api/v1/frontier/bsa63/export", json=bsa_payload)
    assert bsa_pdf.status_code == 200 and bsa_pdf.content.startswith(b"%PDF")

    # 6. Automated Limitation, Court-Fee & Forum Router
    fr = client.post(
        "/api/v1/frontier/forum-router",
        json={"dispute_type": "consumer", "claim_amount_inr": 1_200_000, "state": "Telangana", "city": "Hyderabad", "cause_of_action_date": "2025-06-01"},
    )
    assert fr.status_code == 200
    assert "District Consumer" in fr.json()["recommended_forum"]
    assert fr.json()["court_fee"]["estimated_fee_inr"] == 400
