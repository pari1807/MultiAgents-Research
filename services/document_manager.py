"""Validated PDF indexing, re-indexing, listing, and corpus-scoped deletion."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from config import Settings, get_settings
from database.repository import Repository
from rag.embedding_service import EmbeddingService
from rag.pdf_loader import load_pdf
from rag.text_chunker import chunk_pages
from rag.vector_store import VectorStore


class DocumentManager:
    def __init__(self, repository: Repository, vector_store: VectorStore,
                 embeddings: EmbeddingService, papers_directory: str | Path = "./data/papers",
                 settings: Settings | None = None):
        self.repository = repository
        self.vector_store = vector_store
        self.embeddings = embeddings
        self.papers_directory = Path(papers_directory).resolve()
        self.papers_directory.mkdir(parents=True, exist_ok=True)
        self.settings = settings or get_settings()

    def _corpus_dir(self, corpus_id: str) -> Path:
        safe = re.sub(r"[^a-zA-Z0-9_-]", "_", corpus_id).strip("_-" )
        if not safe or len(safe) > 100:
            raise ValueError("Invalid corpus ID")
        suffix = hashlib.sha256(corpus_id.encode("utf-8")).hexdigest()[:12]
        target = (self.papers_directory / f"{safe[:80]}_{suffix}").resolve()
        if self.papers_directory not in target.parents:
            raise ValueError("Invalid corpus ID")
        target.mkdir(parents=True, exist_ok=True)
        return target

    def index_pdf(self, corpus_id: str, filename: str, pdf_bytes: bytes):
        paper = load_pdf(pdf_bytes, filename=filename, max_size_mb=self.settings.max_upload_size_mb)
        chunks = chunk_pages(paper.pages, chunk_words=self.settings.chunk_words,
                             overlap_words=self.settings.chunk_overlap_words)
        if not chunks:
            raise ValueError("PDF contains no extractable text")
        embeddings = self.embeddings.embed_documents([chunk.text for chunk in chunks])
        self.vector_store.index_paper(corpus_id, paper, chunks, embeddings)
        folder = self._corpus_dir(corpus_id)
        target = folder / f"{paper.metadata.paper_id}.pdf"
        target.write_bytes(pdf_bytes)
        document_id = hashlib.sha256(f"{corpus_id}:{paper.metadata.paper_id}".encode()).hexdigest()[:32]
        try:
            return self.repository.upsert_document({
                "document_id": document_id, "corpus_id": corpus_id,
                "paper_id": paper.metadata.paper_id, "filename": Path(filename).name,
                "stored_path": str(target), "title": paper.metadata.title,
                "authors": list(paper.metadata.authors),
                "publication_year": paper.metadata.publication_year,
                "doi": paper.metadata.doi, "page_count": paper.metadata.page_count,
                "indexing_status": "INDEXED",
            })
        except Exception:
            self.vector_store.delete_paper(corpus_id, paper.metadata.paper_id)
            target.unlink(missing_ok=True)
            raise

    def reindex(self, document_id: str, corpus_id: str):
        document = self.repository.get_document(document_id, corpus_id)
        if document is None:
            return None
        path = Path(document.stored_path).resolve()
        if self.papers_directory not in path.parents:
            raise ValueError("Stored document path escaped the papers directory")
        return self.index_pdf(corpus_id, document.filename, path.read_bytes())

    def list_documents(self, corpus_id: str | None = None):
        return self.repository.list_documents(corpus_id)

    def delete(self, document_id: str, corpus_id: str) -> bool:
        document = self.repository.get_document(document_id, corpus_id)
        if document is None:
            return False
        stored = Path(document.stored_path).resolve()
        if self.papers_directory not in stored.parents:
            raise ValueError("Stored document path escaped the papers directory")
        self.vector_store.delete_paper(corpus_id, document.paper_id)
        self.repository.delete_document(document_id, corpus_id)
        stored.unlink(missing_ok=True)
        return True

