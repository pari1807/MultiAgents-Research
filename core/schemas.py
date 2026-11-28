"""Validated messages exchanged between research agents."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class PaperMetadata(StrictModel):
    paper_id: str
    filename: str
    title: str
    authors: list[str] = Field(default_factory=list)
    publication_year: int | None = None
    doi: str | None = None
    page_count: int | None = Field(default=None, ge=1)


class PaperBibliography(StrictModel):
    paper_id: str
    title: str
    authors: str
    publication_year: int | None = None
    doi: str | None = None
    filename: str


class AgentExecutionEvent(StrictModel):
    agent_name: str
    status: str
    timestamp: str
    error_type: str | None = None
    details: dict[str, str | int | float | bool | None] = Field(default_factory=dict)


class SubQuery(StrictModel):
    query_id: str
    query: str = Field(min_length=3)
    theme: str
    search_intent: str


class QueryAgentInput(StrictModel):
    research_question: str = Field(min_length=8)
    corpus_metadata: list[PaperMetadata] = Field(default_factory=list)
    domain: str | None = None
    objectives: list[str] = Field(default_factory=list)
    time_period: str | None = None
    max_subqueries: int = Field(ge=1, le=20)


class QueryPlan(StrictModel):
    research_question: str
    sub_queries: list[SubQuery] = Field(min_length=1, max_length=20)


class RetrievalAgentInput(StrictModel):
    corpus_id: str
    sub_queries: list[SubQuery] = Field(min_length=1)
    top_k: int = Field(default=10, ge=1, le=100)
    min_similarity: float = Field(default=0.0, ge=0, le=1)
    max_per_paper: int | None = Field(default=3, ge=1)


class Passage(StrictModel):
    corpus_id: str
    passage_id: str
    paper_id: str
    paper_title: str
    authors: list[str]
    publication_year: int | None = None
    doi: str | None = None
    file_name: str
    page_number: int = Field(ge=1)
    chunk_index: int = Field(ge=1)
    start_offset: int = Field(ge=0)
    end_offset: int = Field(ge=0)
    text: str
    relevance_score: float = Field(ge=0, le=1)


class RetrievalResult(StrictModel):
    query_id: str
    passages: list[Passage]


class RetrievalAgentOutput(StrictModel):
    results: list[RetrievalResult]

    @property
    def passages(self) -> list[Passage]:
        unique: dict[str, Passage] = {}
        for result in self.results:
            for passage in result.passages:
                unique[passage.passage_id] = passage
        return list(unique.values())


class SummaryAgentInput(StrictModel):
    research_question: str
    sub_queries: list[SubQuery]
    passages: list[Passage]


class ResearchClaim(StrictModel):
    claim_id: str
    theme: str
    claim: str = Field(min_length=5)
    claim_type: str
    source_passage_ids: list[str] = Field(min_length=1)
    confidence: float = Field(ge=0, le=1)


class SummaryDraft(StrictModel):
    introduction: str
    themes: list[str]
    claims: list[ResearchClaim]
    research_gaps: list[str] = Field(default_factory=list)


class FactCheckAgentInput(StrictModel):
    claims: list[ResearchClaim]
    passages: list[Passage]


class Verdict(StrEnum):
    SUPPORTED = "SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"
    UNSUPPORTED = "UNSUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class FactCheckResult(StrictModel):
    claim_id: str
    claim_text: str | None = None
    verdict: Verdict
    reasoning: str
    supporting_passage_ids: list[str] = Field(default_factory=list)
    contradicting_passage_ids: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    recommended_action: Literal["RETAIN", "CORRECT", "DROP"]
    corrected_wording: str | None = None


class FactCheckAgentOutput(StrictModel):
    results: list[FactCheckResult]


class ContradictionPosition(StrictModel):
    paper_id: str
    claim: str
    passage_ids: list[str] = Field(min_length=1)
    citations: list[str] = Field(default_factory=list)


class Contradiction(StrictModel):
    contradiction_id: str
    theme: str
    position_a: ContradictionPosition
    position_b: ContradictionPosition
    disagreement_type: str
    possible_explanation: str | None = None
    explanation_evidence_ids: list[str] = Field(default_factory=list)
    status: str = "UNRESOLVED"


class ContradictionReport(StrictModel):
    contradictions: list[Contradiction] = Field(default_factory=list)
    analysis_complete: bool = True


class ContradictionAgentInput(StrictModel):
    research_question: str
    claims: list[ResearchClaim]
    passages: list[Passage]


class FinalClaim(StrictModel):
    claim_id: str
    theme: str
    claim: str
    passage_ids: list[str] = Field(min_length=1)
    citations: list[str] = Field(min_length=1)


class LiteratureReport(StrictModel):
    research_question: str
    corpus_overview: str
    introduction: str
    thematic_review: dict[str, list[str]]
    methodologies: list[str]
    major_findings: list[FinalClaim]
    contradictions: list[Contradiction]
    contradiction_analysis_complete: bool = True
    research_gaps_and_limitations: list[str]
    unsupported_claims_removed: list[str]
    fact_check_results: list[FactCheckResult] = Field(default_factory=list)
    bibliography: list[PaperBibliography]


class WriterAgentInput(StrictModel):
    research_question: str
    themes: list[str]


class WriterAgentOutput(StrictModel):
    theme_order: list[str]


class ResearchStartInput(StrictModel):
    research_question: str = Field(min_length=8, max_length=2000)
    corpus_id: str = Field(min_length=1, max_length=120)
    max_subqueries: int | None = Field(default=None, ge=1, le=20)
    domain: str | None = None
    objectives: list[str] = Field(default_factory=list)
    time_period: str | None = None
    research_id: str | None = None


class DocumentInfo(StrictModel):
    document_id: str
    corpus_id: str
    paper_id: str
    filename: str
    title: str
    authors: list[str]
    publication_year: int | None
    doi: str | None
    page_count: int
    indexing_status: str
    upload_date: str


class ResearchStatusResponse(StrictModel):
    research_id: str
    workflow_status: str
    research_question: str
    corpus_id: str
    created_at: str
    error: str | None = None


class ResearchStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    FAILED = "FAILED"
    COMPLETED = "COMPLETED"
    COMPLETED_UNVERIFIED = "COMPLETED_UNVERIFIED"

