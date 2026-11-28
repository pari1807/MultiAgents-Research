"""Per-run state container; evidence is stored immutably as a tuple."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from pydantic import Field

from core.schemas import (AgentExecutionEvent, Contradiction, FactCheckResult, LiteratureReport,
                          PaperMetadata, Passage, QueryPlan, ResearchClaim, ResearchStatus,
                          StrictModel, SummaryDraft)


class ResearchState(StrictModel):
    research_id: str = Field(default_factory=lambda: str(uuid4()))
    research_question: str
    corpus_id: str
    paper_metadata: list[PaperMetadata] = Field(default_factory=list)
    sub_queries: QueryPlan | None = None
    retrieved_passages: tuple[Passage, ...] = ()
    draft_summary: SummaryDraft | None = None
    extracted_claims: list[ResearchClaim] = Field(default_factory=list)
    fact_check_results: list[FactCheckResult] = Field(default_factory=list)
    contradiction_results: list[Contradiction] = Field(default_factory=list)
    supported_claims: list[ResearchClaim] = Field(default_factory=list)
    corrected_claims: list[ResearchClaim] = Field(default_factory=list)
    dropped_claims: list[str] = Field(default_factory=list)
    final_summary: str | None = None
    final_report: LiteratureReport | None = None
    workflow_status: ResearchStatus = ResearchStatus.QUEUED
    execution_logs: list[AgentExecutionEvent] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def record_event(self, agent_name: str, status: str, **details) -> None:
        known = {k: v for k, v in details.items() if k in {"error_type"}}
        extras = {k: v for k, v in details.items() if k not in known}
        self.execution_logs.append(AgentExecutionEvent(
            agent_name=agent_name, status=status,
            timestamp=datetime.now(timezone.utc).isoformat(), error_type=known.get("error_type"),
            details=extras))

