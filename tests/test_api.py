from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from tests.conftest import DeterministicTestEmbeddings

ROOT = Path(__file__).resolve().parents[1]


def test_health_status_and_frontend_root(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    status = client.get("/api/status")
    assert status.status_code == 200
    payload = status.json()
    assert payload["generation"] == "extractive"
    assert payload["retrieval"] == "hybrid"
    assert payload["vector_store"] == "chroma"
    assert payload["history_store"] == "sqlite"

    root = client.get("/")
    assert root.status_code == 200
    assert '<div id="root"></div>' in root.text


def test_upload_validation_rejects_bad_inputs(client: TestClient) -> None:
    exe = client.post("/api/documents", files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")})
    assert exe.status_code == 400

    empty = client.post("/api/documents", files={"file": ("empty.txt", b"   \n", "text/plain")})
    assert empty.status_code == 400

    too_big = client.post("/api/documents", files={"file": ("big.txt", b"a" * (8 * 1024 * 1024 + 1), "text/plain")})
    assert too_big.status_code == 413

    fake_pdf = client.post("/api/documents", files={"file": ("fake.pdf", b"not actually a pdf", "application/pdf")})
    assert fake_pdf.status_code == 400


def test_chat_validation_rejects_invalid_questions(client: TestClient) -> None:
    empty = client.post("/api/chat", json={"question": ""})
    assert empty.status_code == 422

    too_long = client.post("/api/chat", json={"question": "x" * 1001})
    assert too_long.status_code == 422


def test_upload_chat_delete_and_session_persistence(
    test_settings: Settings,
    client: TestClient,
) -> None:
    pdf_bytes = (ROOT / "sample-lakeside-community-center-guide.pdf").read_bytes()
    upload = client.post(
        "/api/documents",
        files={"file": ("lakeside.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload.status_code == 201
    doc_id = upload.json()["document"]["id"]
    assert upload.json()["document"]["chunks"] >= 1

    listed = client.get("/api/documents")
    assert listed.status_code == 200
    assert len(listed.json()["documents"]) == 1

    answerable = client.post(
        "/api/chat",
        json={"question": "What time does the center close on Saturdays?"},
    )
    assert answerable.status_code == 200
    ans_data = answerable.json()
    assert ans_data["mode"] == "extractive"
    assert "4:00 p.m." in ans_data["answer"]
    assert "[1]" in ans_data["answer"]

    unsupported = client.post(
        "/api/chat",
        json={"question": "What is the CEO's favorite color?"},
    )
    assert unsupported.status_code == 200
    assert unsupported.json()["mode"] == "abstained"

    # A separate session should not see this session's documents or history.
    other_client = TestClient(
        create_app(settings=test_settings, embedding_service=DeterministicTestEmbeddings())
    )
    assert other_client.get("/api/documents").json()["documents"] == []
    assert other_client.get("/api/chat/history").json()["turns"] == []

    # Simulate a server restart with the same session cookie.
    restarted_client = TestClient(
        create_app(settings=test_settings, embedding_service=DeterministicTestEmbeddings()),
        cookies=client.cookies,
    )
    restored_docs = restarted_client.get("/api/documents").json()["documents"]
    assert len(restored_docs) == 1
    assert restored_docs[0]["id"] == doc_id

    restored_history = restarted_client.get("/api/chat/history").json()["turns"]
    assert len(restored_history) == 2

    cleared = restarted_client.delete("/api/chat/history")
    assert cleared.status_code == 200
    assert restarted_client.get("/api/chat/history").json()["turns"] == []

    deleted = restarted_client.delete(f"/api/documents/{doc_id}")
    assert deleted.status_code == 200
    assert restarted_client.get("/api/documents").json()["documents"] == []


def test_openai_citation_verification(
    test_settings: Settings,
    monkeypatch,
) -> None:
    openai_settings = Settings(
        app_directory=test_settings.app_directory,
        frontend_dist_directory=test_settings.frontend_dist_directory,
        chroma_path=test_settings.chroma_path,
        chat_history_path=test_settings.chat_history_path,
        openai_api_key="sk-test-key",
        environment="test",
    )
    app = create_app(
        settings=openai_settings,
        embedding_service=DeterministicTestEmbeddings(),
    )
    client = TestClient(app)
    txt = (ROOT / "sample-lakeside-community-center.txt").read_bytes()
    assert client.post("/api/documents", files={"file": ("lakeside.txt", txt, "text/plain")}).status_code == 201

    monkeypatch.setattr(
        "app.routers.chat.generate_openai_answer",
        lambda **_: "The center closes at 4:00 p.m. on Saturdays [1].",
    )
    ok_res = client.post("/api/chat", json={"question": "When does the center close on Saturdays?"})
    assert ok_res.status_code == 200
    assert ok_res.json()["mode"] == "generated"

    monkeypatch.setattr(
        "app.routers.chat.generate_openai_answer",
        lambda **_: "The center closes at 4:00 p.m. [99].",
    )
    bad_res = client.post("/api/chat", json={"question": "When does the center close on Saturdays?"})
    assert bad_res.status_code == 200
    assert bad_res.json()["mode"] == "citation_check_failed"
