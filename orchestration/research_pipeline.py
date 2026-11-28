"""Per-run Microsoft Agent Framework workflow for literature review execution."""

from __future__ import annotations

import asyncio
import inspect
import logging
from collections.abc import Callable

from agent_framework import workflow

from agents.contradiction_agent import ContradictionAgent
from agents.fact_check_agent import FactCheckAgent
from agents.query_agent import QueryAgent
from agents.retrieval_agent import RetrievalAgent
from agents.summary_agent import SummaryAgent
from agents.writer_agent import WriterAgent
from config import get_settings
from core.schemas import (AgentExecutionEvent, ContradictionAgentInput, ContradictionReport,
                          FactCheckAgentInput, PaperMetadata, QueryPlan, ResearchStartInput, ResearchStatus,
                          RetrievalAgentInput, SummaryAgentInput)
from core.state import ResearchState

logger = logging.getLogger(__name__)


class ResearchPipeline:
    def __init__(self, query_agent: QueryAgent, retrieval_agent: RetrievalAgent,
                 summary_agent: SummaryAgent, fact_check_agent: FactCheckAgent,
                 contradiction_agent: ContradictionAgent, writer_agent: WriterAgent,
                 paper_metadata_provider: Callable[[str], list[PaperMetadata]] | None = None,
                 event_sink: Callable[[str, AgentExecutionEvent], object] | None = None):
        self.query_agent = query_agent
        self.retrieval_agent = retrieval_agent
        self.summary_agent = summary_agent
        self.fact_check_agent = fact_check_agent
        self.contradiction_agent = contradiction_agent
        self.writer_agent = writer_agent
        self.paper_metadata_provider = paper_metadata_provider or (lambda _corpus_id: [])
        self.event_sink = event_sink

    async def _execute(self, request: ResearchStartInput) -> ResearchState:
        state = ResearchState(research_question=request.research_question, corpus_id=request.corpus_id,
                              paper_metadata=self.paper_metadata_provider(request.corpus_id),
                              workflow_status=ResearchStatus.RUNNING,
                              **({"research_id": request.research_id} if request.research_id else {}))
        settings = get_settings()

        async def emit(agent_name: str, status: str, **details):
            state.record_event(agent_name, status, **details)
            if self.event_sink:
                outcome = self.event_sink(state.research_id, state.execution_logs[-1])
                if inspect.isawaitable(outcome):
                    await outcome

        async def stage(name: str, fn, *args, completion_details: dict | None = None):
            await emit(name, "RUNNING")
            try:
                result = await fn(*args)
                metrics = completion_details(result) if callable(completion_details) else (completion_details or {})
                await emit(name, "COMPLETED", **metrics)
                return result
            except Exception as exc:
                await emit(name, "FAILED", error_type=type(exc).__name__)
                logger.error("Research stage failed", extra={"research_id": state.research_id,
                             "agent_name": name, "error_type": type(exc).__name__})
                raise

        try:
            query_plan: QueryPlan = await stage(
                "QueryAgent", self.query_agent.run, request.research_question,
                state.paper_metadata, request.domain, request.objectives, request.time_period)
            if request.max_subqueries and len(query_plan.sub_queries) > request.max_subqueries:
                query_plan = query_plan.model_copy(update={
                    "sub_queries": query_plan.sub_queries[:request.max_subqueries]})
            state.sub_queries = query_plan

            retrieval = await stage("RetrievalAgent", self.retrieval_agent.run,
                RetrievalAgentInput(corpus_id=request.corpus_id,
                    sub_queries=query_plan.sub_queries, top_k=settings.retrieval_top_k,
                    min_similarity=settings.min_similarity,
                    max_per_paper=settings.max_passages_per_paper),
                completion_details=lambda result: {"passage_count": len(result.passages)})
            state.retrieved_passages = tuple(retrieval.passages)
            if not state.retrieved_passages:
                await emit("SummaryAgent", "SKIPPED", reason="no_evidence")
                await emit("FactCheckAgent", "SKIPPED", reason="no_evidence")
                await emit("ContradictionAgent", "SKIPPED", reason="no_evidence")
                await emit("WriterAgent", "SKIPPED", reason="no_evidence")
                state.workflow_status = ResearchStatus.COMPLETED_UNVERIFIED
                state.final_summary = "The selected corpus did not provide relevant passages for this question. No factual findings were generated."
                from core.schemas import LiteratureReport
                state.final_report = LiteratureReport(
                    research_question=request.research_question,
                    corpus_overview=f"No relevant evidence passages were found in corpus {request.corpus_id}.",
                    introduction="No factual findings were generated because retrieval returned no evidence.",
                    thematic_review={}, methodologies=[], major_findings=[], contradictions=[],
                    contradiction_analysis_complete=False, research_gaps_and_limitations=[],
                    unsupported_claims_removed=[], fact_check_results=[], bibliography=[])
                state.final_summary = _render_markdown(state.final_report)
                return state

            draft = await stage("SummaryAgent", self.summary_agent.run,
                SummaryAgentInput(research_question=request.research_question,
                                  sub_queries=query_plan.sub_queries,
                                  passages=list(state.retrieved_passages)),
                completion_details=lambda result: {"claim_count": len(result.claims)})
            state.draft_summary = draft
            state.extracted_claims = draft.claims

            # Fan out two independent critics after synthesis; join before writing.
            await emit("FactCheckAgent", "RUNNING")
            await emit("ContradictionAgent", "RUNNING")
            fact_task = self.fact_check_agent.run(FactCheckAgentInput(
                claims=draft.claims, passages=list(state.retrieved_passages)))
            contradiction_task = self.contradiction_agent.run(ContradictionAgentInput(
                research_question=request.research_question, claims=draft.claims,
                passages=list(state.retrieved_passages)))
            fact_result, contradiction_result = await asyncio.gather(
                fact_task, contradiction_task, return_exceptions=True)
            if isinstance(fact_result, BaseException):
                await emit("FactCheckAgent", "FAILED", error_type=type(fact_result).__name__)
                await emit("ContradictionAgent",
                    "FAILED" if isinstance(contradiction_result, BaseException) else "COMPLETED",
                    **({"error_type": type(contradiction_result).__name__}
                       if isinstance(contradiction_result, BaseException) else {}))
                state.workflow_status = ResearchStatus.FAILED
                return state
            state.fact_check_results = fact_result.results
            await emit("FactCheckAgent", "COMPLETED",
                        verified_count=sum(r.verdict.value == "SUPPORTED" for r in fact_result.results),
                        claim_count=len(fact_result.results))
            state.supported_claims = [claim for claim in draft.claims
                if next(r for r in fact_result.results if r.claim_id == claim.claim_id).verdict.value == "SUPPORTED"
                and next(r for r in fact_result.results if r.claim_id == claim.claim_id).recommended_action == "RETAIN"]
            state.dropped_claims = [claim.claim for claim in draft.claims
                                    if claim not in state.supported_claims]

            if isinstance(contradiction_result, BaseException):
                await emit("ContradictionAgent", "FAILED",
                                   error_type=type(contradiction_result).__name__)
                contradiction_result = ContradictionReport(contradictions=[], analysis_complete=False)
            else:
                await emit("ContradictionAgent", "COMPLETED",
                           contradiction_count=len(contradiction_result.contradictions))
            state.contradiction_results = contradiction_result.contradictions

            report = await stage("WriterAgent", self.writer_agent.run,
                request.research_question, request.corpus_id, draft, fact_result.results,
                contradiction_result.contradictions, state.retrieved_passages,
                contradiction_result.analysis_complete,
                completion_details=lambda result: {"approved_claim_count": len(result.major_findings)})
            state.final_report = report
            state.final_summary = _render_markdown(report)
            state.workflow_status = ResearchStatus.COMPLETED
        except Exception as exc:
            state.workflow_status = ResearchStatus.FAILED
            logger.error("Research workflow failed", extra={"research_id": state.research_id,
                         "error_type": type(exc).__name__})
        return state

    async def run(self, request: ResearchStartInput) -> ResearchState:
        """Create a fresh framework workflow so each research run has isolated state."""
        @workflow(name="Evidence-grounded literature review",
                  description="Query, retrieve, synthesize, critique in parallel, then validate and write")
        async def execute(input_data: ResearchStartInput) -> ResearchState:
            return await self._execute(input_data)

        instance = execute.build()
        result = await instance.run(request)
        outputs = result.get_outputs()
        if not outputs or not isinstance(outputs[-1], ResearchState):
            raise RuntimeError("Microsoft Agent Framework workflow produced no ResearchState output")
        return outputs[-1]


def _render_markdown(report) -> str:
    lines = [f"# Literature Review\n\n**Research question:** {report.research_question}",
             f"\n{report.corpus_overview}", "\n## Introduction", report.introduction]
    for theme, claims in report.thematic_review.items():
        lines.extend([f"\n## {theme}", *(f"- {claim}" for claim in claims)])
    lines.extend(["\n## Contradictory findings"])
    if not report.contradiction_analysis_complete:
        lines.append("Contradiction analysis was incomplete because the critic failed.")
    for item in report.contradictions:
        lines.append(f"- {item.position_a.claim} [{', '.join(item.position_a.passage_ids)}] vs. "
                     f"{item.position_b.claim} [{', '.join(item.position_b.passage_ids)}]")
    lines.extend(["\n## Unsupported claims removed"])
    lines.extend(f"- {claim}" for claim in report.unsupported_claims_removed)
    return "\n".join(lines)

