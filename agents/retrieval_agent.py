"""Retrieval Agent: searches the selected Chroma corpus for original passages."""

from __future__ import annotations

import asyncio
import logging

from config import get_settings
from core.schemas import Passage, RetrievalAgentInput, RetrievalAgentOutput, RetrievalResult
from rag.retriever import Retriever

logger = logging.getLogger(__name__)


class RetrievalAgent:
    """The only agent with vector-store access; it has no LLM or other tools."""

    def __init__(self, retriever: Retriever):
        self.retriever = retriever

    async def run(self, request: RetrievalAgentInput) -> RetrievalAgentOutput:
        async def search_one(subquery):
            found = await asyncio.to_thread(
                self.retriever.search, request.corpus_id, subquery.query, request.top_k,
                request.min_similarity, None, request.max_per_paper)
            passages = [Passage(
                corpus_id=p.corpus_id, passage_id=p.passage_id, paper_id=p.paper_id, paper_title=p.paper_title,
                authors=list(p.authors), publication_year=p.publication_year,
                doi=p.doi,
                file_name=p.file_name, page_number=p.page_number, chunk_index=p.chunk_index,
                start_offset=p.start_offset, end_offset=p.end_offset, text=p.text,
                relevance_score=p.relevance_score) for p in found]
            return RetrievalResult(query_id=subquery.query_id, passages=passages)

        results = await asyncio.gather(*(search_one(query) for query in request.sub_queries))
        output = RetrievalAgentOutput(results=results)
        logger.info("Retrieval completed", extra={"corpus_id": request.corpus_id,
                    "query_count": len(results), "passage_count": len(output.passages)})
        return output

    @classmethod
    def from_config(cls, persist_directory=None) -> "RetrievalAgent":
        from rag.embedding_service import EmbeddingService
        from rag.vector_store import VectorStore

        settings = get_settings()
        path = persist_directory or settings.chroma_persist_directory
        return cls(Retriever(VectorStore(path), EmbeddingService(settings.embedding_model),
                             reranker_model=settings.reranker_model or None))

