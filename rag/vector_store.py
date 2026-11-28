"""Persistent Chroma storage for original passages and citation metadata."""

from __future__ import annotations

import json
import hashlib
import re
from pathlib import Path
from typing import Any

import chromadb

from rag.pdf_loader import LoadedPaper
from rag.text_chunker import TextChunk


def _collection_name(corpus_id: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", corpus_id).strip("_-" )
    if not safe:
        raise ValueError("Invalid corpus_id")
    suffix = hashlib.sha256(corpus_id.encode("utf-8")).hexdigest()[:12]
    return f"corpus_{safe[:42]}_{suffix}"[:63]


class VectorStore:
    def __init__(self, persist_directory: str | Path):
        path = Path(persist_directory)
        path.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(path))

    def _collection(self, corpus_id: str):
        return self.client.get_or_create_collection(
            _collection_name(corpus_id), metadata={"hnsw:space": "cosine"})

    def index_paper(self, corpus_id: str, paper: LoadedPaper, chunks: list[TextChunk],
                    embeddings: list[list[float]]) -> int:
        if len(chunks) != len(embeddings):
            raise ValueError("One embedding is required per chunk")
        collection = self._collection(corpus_id)
        if not chunks:
            return 0
        meta = paper.metadata
        collection.upsert(
            ids=[chunk.passage_id for chunk in chunks],
            documents=[chunk.text for chunk in chunks],
            embeddings=embeddings,
            metadatas=[{
                "corpus_id": corpus_id, "paper_id": meta.paper_id, "paper_title": meta.title,
                "authors_json": json.dumps(meta.authors),
                "publication_year": meta.publication_year if meta.publication_year is not None else -1,
                "doi": meta.doi or "", "file_name": meta.filename,
                "page_number": chunk.page_number, "chunk_index": chunk.chunk_index,
                "start_offset": chunk.start_offset, "end_offset": chunk.end_offset,
            } for chunk in chunks])
        return len(chunks)

    def query(self, corpus_id: str, embedding: list[float], top_k: int = 10,
              where: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        collection = self._collection(corpus_id)
        if collection.count() == 0:
            return []
        result = collection.query(query_embeddings=[embedding], n_results=min(top_k, collection.count()),
                                  where=where, include=["documents", "metadatas", "distances"])
        rows = []
        for pid, doc, metadata, distance in zip(result["ids"][0], result["documents"][0],
                                                result["metadatas"][0], result["distances"][0]):
            rows.append({"passage_id": pid, "text": doc, "metadata": metadata,
                         "relevance_score": max(0.0, min(1.0, 1.0 - float(distance)))})
        return rows

    def delete_paper(self, corpus_id: str, paper_id: str) -> None:
        collection = self._collection(corpus_id)
        collection.delete(where={"paper_id": paper_id})

    def list_papers(self, corpus_id: str) -> list[dict[str, Any]]:
        collection = self._collection(corpus_id)
        data = collection.get(include=["metadatas"])
        papers: dict[str, dict[str, Any]] = {}
        for metadata in data["metadatas"] or []:
            pid = metadata["paper_id"]
            papers[pid] = {
                "paper_id": pid, "title": metadata["paper_title"],
                "filename": metadata["file_name"], "authors": json.loads(metadata["authors_json"]),
                "publication_year": metadata["publication_year"] if metadata["publication_year"] >= 0 else None,
            }
        return list(papers.values())

