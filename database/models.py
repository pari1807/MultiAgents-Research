from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (UniqueConstraint("corpus_id", "paper_id", name="uq_document_corpus_paper"),)

    document_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    corpus_id: Mapped[str] = mapped_column(String(120), index=True)
    paper_id: Mapped[str] = mapped_column(String(80), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    stored_path: Mapped[str] = mapped_column(String(1000))
    title: Mapped[str] = mapped_column(String(1000))
    authors: Mapped[list] = mapped_column(JSON, default=list)
    publication_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    doi: Mapped[str | None] = mapped_column(String(300), nullable=True)
    page_count: Mapped[int] = mapped_column(Integer)
    indexing_status: Mapped[str] = mapped_column(String(32), default="INDEXED")
    upload_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ResearchSession(Base):
    __tablename__ = "research_sessions"

    research_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    research_question: Mapped[str] = mapped_column(Text)
    corpus_id: Mapped[str] = mapped_column(String(120), index=True)
    workflow_status: Mapped[str] = mapped_column(String(32), default="QUEUED")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    execution_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    research_id: Mapped[str] = mapped_column(ForeignKey("research_sessions.research_id"), index=True)
    agent_name: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(32))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(300), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict)


class Claim(Base):
    __tablename__ = "claims"
    __table_args__ = (UniqueConstraint("research_id", "claim_id", name="uq_claim_research_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    research_id: Mapped[str] = mapped_column(ForeignKey("research_sessions.research_id"), index=True)
    claim_id: Mapped[str] = mapped_column(String(32))
    claim_text: Mapped[str] = mapped_column(Text)
    verdict: Mapped[str] = mapped_column(String(32))
    evidence_ids: Mapped[list] = mapped_column(JSON, default=list)


class EvidenceRecord(Base):
    __tablename__ = "research_evidence"
    __table_args__ = (UniqueConstraint("research_id", "passage_id", name="uq_research_passage"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    research_id: Mapped[str] = mapped_column(ForeignKey("research_sessions.research_id"), index=True)
    corpus_id: Mapped[str] = mapped_column(String(120), index=True)
    passage_id: Mapped[str] = mapped_column(String(100), index=True)
    paper_id: Mapped[str] = mapped_column(String(80))
    paper_title: Mapped[str] = mapped_column(String(1000))
    authors: Mapped[list] = mapped_column(JSON)
    publication_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    doi: Mapped[str | None] = mapped_column(String(300), nullable=True)
    file_name: Mapped[str] = mapped_column(String(255))
    page_number: Mapped[int] = mapped_column(Integer)
    chunk_index: Mapped[int] = mapped_column(Integer)
    start_offset: Mapped[int] = mapped_column(Integer)
    end_offset: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    relevance_score: Mapped[float] = mapped_column()


class ContradictionRecord(Base):
    __tablename__ = "contradictions"

    contradiction_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    research_id: Mapped[str] = mapped_column(ForeignKey("research_sessions.research_id"), index=True)
    position_a: Mapped[dict] = mapped_column(JSON)
    position_b: Mapped[dict] = mapped_column(JSON)
    source_ids: Mapped[list] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(32))


class Report(Base):
    __tablename__ = "reports"

    report_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    research_id: Mapped[str] = mapped_column(ForeignKey("research_sessions.research_id"), unique=True, index=True)
    report_content: Mapped[str] = mapped_column(Text)
    report_json: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

