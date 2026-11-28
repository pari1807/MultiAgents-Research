from types import SimpleNamespace

import pymupdf
from fastapi.testclient import TestClient

from api.main import app
from database.connection import build_engine, build_session_factory, initialize_database
from database.repository import Repository
from services.document_manager import DocumentManager
from rag.vector_store import VectorStore


class FixedEmbeddings:
    def embed_documents(self, texts):
        return [[1.0, 0.0, 0.0] for _ in texts]


def sample_pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_textbox(pymupdf.Rect(50, 50, 550, 750), "A source passage for a test paper. " * 30)
    result = doc.tobytes()
    doc.close()
    return result


def test_document_manager_indexes_and_deletes_only_from_requested_corpus(tmp_path):
    engine = build_engine("sqlite:///:memory:")
    initialize_database(engine)
    repo = Repository(build_session_factory(engine))
    manager = DocumentManager(repo, VectorStore(tmp_path / "chroma"), FixedEmbeddings(),
                              tmp_path / "papers")
    record = manager.index_pdf("test corpus", "paper.pdf", sample_pdf())
    assert record.indexing_status == "INDEXED"
    assert manager.list_documents("test corpus")[0].paper_id == record.paper_id
    assert manager.delete(record.document_id, "wrong corpus") is False
    assert manager.list_documents("test corpus")
    assert manager.delete(record.document_id, "test corpus") is True
    assert not manager.list_documents("test corpus")


def test_api_token_protects_document_endpoints(monkeypatch):
    monkeypatch.setattr("api.security.get_settings", lambda: SimpleNamespace(app_api_token="test-secret"))
    with TestClient(app) as client:
        assert client.get("/api/v1/documents").status_code == 401
        assert client.get("/api/v1/documents", headers={"Authorization": "Bearer test-secret"}).status_code == 200
        bad_pdf = client.post("/api/v1/documents/upload", data={"corpus_id": "c"},
            files={"files": ("paper.pdf", b"not a PDF", "application/pdf")},
            headers={"Authorization": "Bearer test-secret"})
        assert bad_pdf.status_code == 422
        assert client.get("/api/v1/health").status_code == 200

