"""Contradiction Agent: preserves evidence-backed disagreements across papers."""

from __future__ import annotations

import logging

from agent_framework import Agent

from core.exceptions import AgentOutputError
from core.llm_client import LLMClient
from core.prompts import UNTRUSTED_EVIDENCE_RULE
from core.schemas import ContradictionAgentInput, ContradictionReport
from services.citation_manager import citation_for

logger = logging.getLogger(__name__)

CONTRADICTION_AGENT_INSTRUCTIONS = f"""You compare claims and original passages across distinct research papers.
{UNTRUSTED_EVIDENCE_RULE}
Report a contradiction only when at least two papers address a sufficiently
comparable question and their sourced results, conclusions, numbers, or
interpretations conflict. Different samples, measures, or task settings alone
are not contradictions; mention them as context where the papers explicitly say
so. Preserve both sides. Never claim one paper disproves another. Only list a
possible explanation when supplied passages support it; otherwise leave it null
and use UNRESOLVED. Each position must cite real passage IDs from its own paper.
Return JSON matching ContradictionReport: {{"contradictions": [...],
"analysis_complete": true}}. Do not summarize unrelated findings."""


class ContradictionAgent:
    def __init__(self, llm: LLMClient):
        self.llm = llm
        self.agent: Agent = llm.create_agent("ContradictionAgent", CONTRADICTION_AGENT_INSTRUCTIONS)

    async def run(self, request: ContradictionAgentInput) -> ContradictionReport:
        report = await self.llm.run_structured(self.agent, request, ContradictionReport)
        evidence = {passage.passage_id: passage for passage in request.passages}
        for item in report.contradictions:
            ids_a, ids_b = item.position_a.passage_ids, item.position_b.passage_ids
            if not set(ids_a + ids_b + item.explanation_evidence_ids) <= evidence.keys():
                raise AgentOutputError(f"Contradiction {item.contradiction_id} has unknown evidence IDs")
            papers_a = {evidence[pid].paper_id for pid in ids_a}
            papers_b = {evidence[pid].paper_id for pid in ids_b}
            if papers_a != {item.position_a.paper_id} or papers_b != {item.position_b.paper_id}:
                raise AgentOutputError(f"Contradiction {item.contradiction_id} position cites the wrong paper")
            if item.position_a.paper_id == item.position_b.paper_id:
                raise AgentOutputError("Contradiction positions must come from different papers")
            item.position_a.citations = list(dict.fromkeys(citation_for(evidence[pid]) for pid in ids_a))
            item.position_b.citations = list(dict.fromkeys(citation_for(evidence[pid]) for pid in ids_b))
        logger.info("Contradiction analysis completed", extra={"contradiction_count":
                    len(report.contradictions)})
        return report

