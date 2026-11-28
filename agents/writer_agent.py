"""Writer Agent: organizes already approved claims without inventing findings."""

from __future__ import annotations

import logging

from agent_framework import Agent

from core.exceptions import AgentOutputError
from core.llm_client import LLMClient
from core.schemas import (Contradiction, FactCheckResult, LiteratureReport, Passage,
                          ResearchClaim, SummaryDraft, Verdict, WriterAgentInput,
                          WriterAgentOutput)
from services.citation_manager import CitationManager, citation_for

logger = logging.getLogger(__name__)

WRITER_AGENT_INSTRUCTIONS = """You are the Writer Agent, the final publishing stage. You may only organize
the supplied theme names into an order. Do not create prose, claims, findings, or
citations. Return a JSON object {\"theme_order\": [theme names]} containing only
the supplied names. The application will assemble report text from fact-checked
claim wording and stored source metadata."""


class WriterAgent:
    def __init__(self, llm: LLMClient, citations: CitationManager | None = None):
        self.llm = llm
        self.agent: Agent = llm.create_agent("WriterAgent", WRITER_AGENT_INSTRUCTIONS)
        self.citations = citations or CitationManager()

    async def run(self, research_question: str, corpus_id: str, draft: SummaryDraft,
                  fact_checks: list[FactCheckResult], contradictions: list[Contradiction],
                  passages: tuple[Passage, ...] | list[Passage],
                  contradiction_analysis_complete: bool = True) -> LiteratureReport:
        claim_by_id = {claim.claim_id: claim for claim in draft.claims}
        checks = {result.claim_id: result for result in fact_checks}
        if set(checks) != set(claim_by_id):
            raise AgentOutputError("Writer requires a fact-check verdict for every draft claim")
        approved = [claim_by_id[cid] for cid, verdict in checks.items()
                    if verdict.verdict == Verdict.SUPPORTED and verdict.recommended_action == "RETAIN"]
        themes = list(dict.fromkeys(claim.theme for claim in approved))
        plan = await self.llm.run_structured(self.agent, WriterAgentInput(
            research_question=research_question, themes=themes), WriterAgentOutput)
        if len(plan.theme_order) != len(set(plan.theme_order)) or not set(plan.theme_order) <= set(themes):
            raise AgentOutputError("Writer returned invalid theme names")
        ordered_themes = plan.theme_order + [theme for theme in themes if theme not in plan.theme_order]
        passage_map = {passage.passage_id: passage for passage in passages}
        final_claims = []
        themed: dict[str, list[str]] = {}
        bibliography: dict[str, dict] = {}
        methods: list[str] = []
        gaps: list[str] = []
        for claim in approved:
            result = checks[claim.claim_id]
            sources = [pid for pid in result.supporting_passage_ids if pid in passage_map]
            if not sources:
                raise AgentOutputError(f"Supported claim {claim.claim_id} has no usable supporting passage")
            refs = [passage_map[pid] for pid in sources]
            citations = list(dict.fromkeys(citation_for(p) for p in refs))
            final_claims.append({"claim_id": claim.claim_id, "theme": claim.theme,
                                 "claim": claim.claim, "passage_ids": sources,
                                 "citations": citations})
            themed.setdefault(claim.theme, []).append(
                f"{claim.claim} {' '.join(citations)}")
            if claim.claim_type == "methodology":
                methods.append(f"{claim.claim} {' '.join(citations)}")
            if claim.claim_type == "research_gap":
                gaps.append(f"{claim.claim} {' '.join(citations)}")
            for p in refs:
                bibliography[p.paper_id] = {
                    "paper_id": p.paper_id, "title": p.paper_title,
                    "authors": ", ".join(p.authors), "publication_year": p.publication_year,
                    "doi": p.doi, "filename": p.file_name,
                }
        for item in contradictions:
            for position in (item.position_a, item.position_b):
                for pid in position.passage_ids:
                    p = passage_map[pid]
                    bibliography[p.paper_id] = {
                        "paper_id": p.paper_id, "title": p.paper_title,
                        "authors": ", ".join(p.authors), "publication_year": p.publication_year,
                        "doi": p.doi, "filename": p.file_name,
                    }
        ordered_thematic = {theme: themed[theme] for theme in ordered_themes if theme in themed}
        report = LiteratureReport(
            research_question=research_question,
            corpus_overview=f"Evidence retrieved from {len(bibliography)} paper(s) in corpus {corpus_id}.",
            introduction=f"This corpus-only review addresses: {research_question}",
            thematic_review=ordered_thematic,
            methodologies=methods,
            major_findings=final_claims,
            contradictions=contradictions,
            contradiction_analysis_complete=contradiction_analysis_complete,
            research_gaps_and_limitations=gaps,
            unsupported_claims_removed=[claim.claim for claim in draft.claims if claim not in approved],
            fact_check_results=fact_checks,
            bibliography=list(bibliography.values()),
        )
        report = self.citations.validate(report, corpus_id=corpus_id, passages=passages,
                                          approved_claims=approved, fact_checks=fact_checks)
        logger.info("Report validated", extra={"approved_claims": len(approved),
                    "dropped_claims": len(report.unsupported_claims_removed)})
        return report

