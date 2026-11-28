"""Query Agent: decomposes a question without producing findings."""

from __future__ import annotations

import logging

from agent_framework import Agent

from config import get_settings
from core.exceptions import AgentOutputError
from core.llm_client import LLMClient
from core.prompts import UNTRUSTED_EVIDENCE_RULE
from core.schemas import PaperMetadata, QueryAgentInput, QueryPlan

logger = logging.getLogger(__name__)

QUERY_AGENT_INSTRUCTIONS = f"""You are the Query Agent in an academic literature review pipeline.
{UNTRUSTED_EVIDENCE_RULE}
Your sole task is to turn the supplied research question and corpus metadata into
several distinct, searchable sub-queries. Include relevant definitions, study
methods, outcomes, limitations, and potentially conflicting perspectives when
these fit the question. Never answer the question or state literature findings.
Search only the provided indexed corpus. Return only a JSON object matching this
schema: {{"research_question": string, "sub_queries": [{{"query_id": "Q01",
"query": string, "theme": string, "search_intent": string}}]}}.
Use between 5 and the configured maximum number of queries, unless the question
is narrow enough to justify fewer. Avoid redundant queries."""


class QueryAgent:
    def __init__(self, llm: LLMClient):
        self.llm = llm
        self.agent: Agent = llm.create_agent("QueryAgent", QUERY_AGENT_INSTRUCTIONS)
        self.max_subqueries = get_settings().max_subqueries

    async def run(self, research_question: str, corpus_metadata: list[PaperMetadata] | None = None,
                  domain: str | None = None, objectives: list[str] | None = None,
                  time_period: str | None = None) -> QueryPlan:
        if len(research_question.strip()) < 8:
            raise ValueError("Research question must contain at least 8 characters")
        payload = QueryAgentInput(
            research_question=research_question.strip(), domain=domain,
            objectives=objectives or [], time_period=time_period,
            corpus_metadata=corpus_metadata or [], max_subqueries=self.max_subqueries)
        logger.info("Query Agent started", extra={"agent_name": "QueryAgent"})
        result = await self.llm.run_structured(self.agent, payload, QueryPlan)
        if len(result.sub_queries) > self.max_subqueries:
            raise AgentOutputError(
                f"Query Agent returned {len(result.sub_queries)} sub-queries; maximum is {self.max_subqueries}")
        normalized = [item.model_copy(update={"query_id": f"Q{i:02d}"})
                      for i, item in enumerate(result.sub_queries, start=1)]
        return result.model_copy(update={"research_question": research_question.strip(),
                                         "sub_queries": normalized})

