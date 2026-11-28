"""Small repository layer; sessions never escape a repository method."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select

from database.models import (AgentExecution, Claim, ContradictionRecord, Document, EvidenceRecord, Report,
                             ResearchSession)


class Repository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def upsert_document(self, values: dict) -> Document:
        with self.session_factory.begin() as session:
            existing = session.scalar(select(Document).where(
                Document.corpus_id == values["corpus_id"], Document.paper_id == values["paper_id"]))
            if existing:
                for key, value in values.items():
                    setattr(existing, key, value)
                return existing
            document = Document(document_id=values["document_id"], **{
                k: v for k, v in values.items() if k != "document_id"})
            session.add(document)
            session.flush()
            return document

    def list_documents(self, corpus_id: str | None = None) -> list[Document]:
        with self.session_factory() as session:
            query = select(Document).order_by(Document.upload_date.desc())
            if corpus_id:
                query = query.where(Document.corpus_id == corpus_id)
            return list(session.scalars(query))

    def get_document(self, document_id: str, corpus_id: str | None = None) -> Document | None:
        with self.session_factory() as session:
            query = select(Document).where(Document.document_id == document_id)
            if corpus_id:
                query = query.where(Document.corpus_id == corpus_id)
            return session.scalar(query)

    def delete_document(self, document_id: str, corpus_id: str) -> Document | None:
        with self.session_factory.begin() as session:
            document = session.scalar(select(Document).where(
                Document.document_id == document_id, Document.corpus_id == corpus_id))
            if document:
                session.delete(document)
            return document

    def create_research(self, question: str, corpus_id: str, research_id: str | None = None) -> ResearchSession:
        with self.session_factory.begin() as session:
            record = ResearchSession(research_id=research_id or str(uuid4()),
                                     research_question=question, corpus_id=corpus_id)
            session.add(record)
            session.flush()
            return record

    def update_research(self, research_id: str, status: str) -> None:
        with self.session_factory.begin() as session:
            record = session.get(ResearchSession, research_id)
            if record:
                record.workflow_status = status

    def get_research(self, research_id: str) -> ResearchSession | None:
        with self.session_factory() as session:
            return session.get(ResearchSession, research_id)

    def list_research(self) -> list[ResearchSession]:
        with self.session_factory() as session:
            return list(session.scalars(select(ResearchSession).order_by(ResearchSession.created_at.desc())))

    def save_execution_events(self, research_id: str, events) -> None:
        with self.session_factory.begin() as session:
            for event in events:
                session.add(AgentExecution(research_id=research_id, agent_name=event.agent_name,
                    status=event.status, started_at=datetime.now(timezone.utc),
                    completed_at=datetime.now(timezone.utc) if event.status != "RUNNING" else None,
                    error_message=event.error_type))

    def save_execution_event(self, research_id: str, event) -> None:
        timestamp = datetime.fromisoformat(event.timestamp)
        with self.session_factory.begin() as session:
            session.add(AgentExecution(research_id=research_id, agent_name=event.agent_name,
                status=event.status, started_at=timestamp,
                completed_at=timestamp if event.status != "RUNNING" else None,
                error_message=event.error_type, details=event.details))

    def list_execution_events(self, research_id: str) -> list[AgentExecution]:
        with self.session_factory() as session:
            return list(session.scalars(select(AgentExecution).where(
                AgentExecution.research_id == research_id).order_by(AgentExecution.execution_id)))

    def save_evidence(self, research_id: str, passages) -> None:
        with self.session_factory.begin() as session:
            for passage in passages:
                existing = session.scalar(select(EvidenceRecord).where(
                    EvidenceRecord.research_id == research_id,
                    EvidenceRecord.passage_id == passage.passage_id))
                values = passage.model_dump()
                if existing:
                    for key, value in values.items():
                        setattr(existing, key, value)
                else:
                    session.add(EvidenceRecord(research_id=research_id, **values))

    def list_evidence(self, research_id: str) -> list[EvidenceRecord]:
        with self.session_factory() as session:
            return list(session.scalars(select(EvidenceRecord).where(
                EvidenceRecord.research_id == research_id).order_by(EvidenceRecord.paper_id,
                                                                     EvidenceRecord.page_number)))

    def save_report(self, research_id: str, report, markdown: str) -> Report:
        with self.session_factory.begin() as session:
            record = Report(report_id=str(uuid4()), research_id=research_id,
                            report_content=markdown, report_json=report.model_dump(mode="json"))
            session.add(record)
            for item in report.major_findings:
                session.add(Claim(research_id=research_id, claim_id=item.claim_id,
                    claim_text=item.claim, verdict="SUPPORTED", evidence_ids=item.passage_ids))
            for item in report.contradictions:
                session.add(ContradictionRecord(contradiction_id=item.contradiction_id,
                    research_id=research_id, position_a=item.position_a.model_dump(mode="json"),
                    position_b=item.position_b.model_dump(mode="json"),
                    source_ids=item.position_a.passage_ids + item.position_b.passage_ids,
                    status=item.status))
            return record

    def get_report(self, research_id: str) -> Report | None:
        with self.session_factory() as session:
            return session.scalar(select(Report).where(Report.research_id == research_id))

