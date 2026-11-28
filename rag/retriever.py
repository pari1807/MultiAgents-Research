"""Semantic passage retrieval with thresholding and source diversity."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from rag.embedding_service import EmbeddingService
from rag.vector_store import VectorStore


@dataclass(frozen=True, slots=True)
class EvidencePassage:
    corpus_id: str
    passage_id: str
    paper_id: str
    paper_title: str
    authors: tuple[str, ...]
    publication_year: int | None
    doi: str | None
    file_name: str
    page_number: int
    chunk_index: int
    start_offset: int
    end_offset: int
    text: str
    relevance_score: float


class Retriever:
    def __init__(self, store: VectorStore, embeddings: EmbeddingService,
                 reranker_model: str | None = None, reranker=None):
        self.store = store
        self.embeddings = embeddings
        self.reranker_model = reranker_model or ""
        self._reranker = reranker

    def _get_reranker(self):
        if self._reranker is None and self.reranker_model:
            from sentence_transformers import CrossEncoder
            self._reranker = CrossEncoder(self.reranker_model)
        return self._reranker

    def search(self, corpus_id: str, query: str, top_k: int = 10,
               min_similarity: float = 0.0, where: dict[str, Any] | None = None,
               max_per_paper: int | None = None) -> list[EvidencePassage]:
        if top_k < 1:
            raise ValueError("top_k must be positive")
        reranker = self._get_reranker()
        candidate_k = top_k * 3 if reranker else top_k
        raw = self.store.query(corpus_id, self.embeddings.embed_query(query), candidate_k, where)
        raw = [row for row in raw if row["relevance_score"] >= min_similarity]
        if reranker and raw:
            pairs = [(query, row["text"]) for row in raw]
            scores = reranker.predict(pairs, show_progress_bar=False)
            raw = [row for _, row in sorted(zip(scores, raw), key=lambda item: float(item[0]), reverse=True)]
        passages: list[EvidencePassage] = []
        counts: dict[str, int] = {}
        for row in raw:
            md = row["metadata"]
            score = row["relevance_score"]
            paper_id = md["paper_id"]
            if max_per_paper is not None and counts.get(paper_id, 0) >= max_per_paper:
                continue
            import json
            year = md["publication_year"]
            passages.append(EvidencePassage(
                corpus_id, row["passage_id"], paper_id, md["paper_title"], tuple(json.loads(md["authors_json"])),
                year if year >= 0 else None, md.get("doi") or None, md["file_name"], md["page_number"], md["chunk_index"],
                md["start_offset"], md["end_offset"], row["text"], score))
            counts[paper_id] = counts.get(paper_id, 0) + 1
        return passages[:top_k]

