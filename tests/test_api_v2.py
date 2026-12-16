"""Integration tests for apps/api FastAPI v2 endpoints."""

from __future__ import annotations

from pathlib import Path

from apps.api.main import create_app
from fastapi.testclient import TestClient


def test_api_v2_full_flow(tmp_path: Path):
    db_url = f"sqlite:///{(tmp_path / 'test_v2.db').as_posix()}"
    client = TestClient(create_app(database_url=db_url))

    assert client.get("/health").status_code == 200
    assert client.get("/ready").json()["status"] == "ready"
    assert client.get("/metrics").status_code == 200

    # Auth
    reg = client.post(
        "/api/v1/auth/register",
        json={"username": "advocate1", "email": "adv1@nyayaai.in", "password": "StrongPassword123"},
    )
    assert reg.status_code == 200
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200 and me.json()["username"] == "advocate1"

    # Law Converter & KG
    conv = client.get("/api/v1/kg/convert?act=IPC&section=498A")
    assert conv.status_code == 200
    assert conv.json()["mappings"][0]["new_section"] == "85"

    # Chat & SSE Stream
    chat = client.post(
        "/api/v1/chat",
        json={"query": "Explain Section 173 BNSS Zero FIR and e-FIR"},
        headers=headers,
    )
    assert chat.status_code == 200
    body = chat.json()
    assert body["verification"]["overall_status"] in {"verified", "partially_verified"}
    assert len(body["trace"]) >= 5

    stream_resp = client.post(
        "/api/v1/chat/stream",
        json={"query": "What is Section 63 BSA electronic evidence?"},
        headers=headers,
    )
    assert stream_resp.status_code == 200
    assert "event: complete" in stream_resp.text

    # Drafting & DOCX/PDF export
    draft = client.post(
        "/api/v1/drafts/generate",
        json={"template_type": "fir", "fields": {"complainant": "Test User"}},
    )
    assert draft.status_code == 200
    pdf = client.post(
        "/api/v1/drafts/export",
        json={"title": draft.json()["title"], "content": draft.json()["content"], "format": "pdf"},
    )
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")

    # Saved Matters + Feedback + DPDP Export/Erase
    m = client.post(
        "/api/v1/matters",
        json={"title": "BNS 318 Case", "category": "Criminal", "notes": "Filed FIR", "citations": ["BNS 318"]},
        headers=headers,
    )
    assert m.status_code == 200
    fb = client.post(
        "/api/v1/feedback",
        json={"query": "Test Q", "answer_excerpt": "Test A", "rating": "up", "comment": "Accurate"},
        headers=headers,
    )
    assert fb.status_code == 200

    dpdp_exp = client.get("/api/v1/dpdp/export", headers=headers)
    assert dpdp_exp.status_code == 200 and len(dpdp_exp.json()["saved_matters"]) == 1

    dpdp_del = client.delete("/api/v1/dpdp/erase", headers=headers)
    assert dpdp_del.status_code == 200 and dpdp_del.json()["matters_deleted"] == 1

    # Admin overview
    admin = client.get("/api/v1/admin/overview")
    assert admin.status_code == 200 and admin.json()["chunks_indexed"] >= 40
