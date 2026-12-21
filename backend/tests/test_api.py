"""
API-level tests for the FastAPI server (health, scan lookup, upload validation,
bounded in-memory scan storage, and graceful LLM-unavailable chat fallback).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

import src.api as api_module


client = TestClient(api_module.app)


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_get_unknown_scan_returns_404():
    resp = client.get("/api/scans/nonexistent-scan-id")
    assert resp.status_code == 404


def test_analyze_rejects_non_pdf_uploads():
    resp = client.post(
        "/api/analyze",
        files={
            "previous_factsheet": ("prev.txt", b"hello", "text/plain"),
            "current_factsheet": ("curr.pdf", b"%PDF-1.4", "application/pdf"),
        },
    )
    assert resp.status_code == 400
    assert "Only PDF" in resp.json()["detail"]


def test_store_scan_evicts_oldest_beyond_limit(monkeypatch):
    api_module._SCANS.clear()
    monkeypatch.setattr(api_module, "MAX_STORED_SCANS", 2)

    api_module._store_scan("s1", {"scan_id": "s1"})
    api_module._store_scan("s2", {"scan_id": "s2"})
    api_module._store_scan("s3", {"scan_id": "s3"})

    assert list(api_module._SCANS.keys()) == ["s2", "s3"]
    api_module._SCANS.clear()


def test_chat_degrades_gracefully_when_llm_unavailable(monkeypatch):
    api_module._SCANS.clear()
    api_module._store_scan(
        "scan-1",
        {"fund": {"scheme_name": "Test Fund"}, "findings": [], "brief": {}},
    )

    class _Unavailable:
        available = False
        text = None

    monkeypatch.setattr(api_module, "chat_answer", lambda q, ctx: _Unavailable())

    resp = client.post("/api/scans/scan-1/chat", json={"question": "What changed?"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["available"] is False
    assert "right now. You can still browse" in data["answer"]
    api_module._SCANS.clear()
