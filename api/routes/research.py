from __future__ import annotations

import asyncio
import logging
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from agents.contradiction_agent import ContradictionAgent
from agents.fact_check_agent import FactCheckAgent
from agents.query_agent import QueryAgent
from agents.retrieval_agent import RetrievalAgent
from agents.summary_agent import SummaryAgent
from agents.writer_agent import WriterAgent
from api.security import require_api_token
from core.llm_client import LLMClient
from core.schemas import AgentExecutionEvent, PaperMetadata, ResearchStartInput, ResearchStatusResponse
from database.models import utcnow
from orchestration.research_pipeline import ResearchPipeline

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/research", tags=["research"],
                   dependencies=[Depends(require_api_token)])


async def run_research_job(request: Request, input_data: ResearchStartInput) -> None:
    repo = request.app.state.repository
    await asyncio.to_thread(repo.update_research, input_data.research_id, "RUNNING")
    try:
        llm = LLMClient(request.app.state.settings)
        def paper_metadata(corpus_id: str):
            rows = repo.list_documents(corpus_id)
            return [PaperMetadata(paper_id=row.paper_id, filename=row.filename, title=row.title,
                authors=row.authors, publication_year=row.publication_year, doi=row.doi,
                page_count=row.page_count) for row in rows]

        async def event_sink(research_id, event):
            await asyncio.to_thread(repo.save_execution_event, research_id, event)

        pipeline = ResearchPipeline(
            QueryAgent(llm), RetrievalAgent.from_config(request.app.state.settings.chroma_persist_directory),
            SummaryAgent(llm), FactCheckAgent(llm), ContradictionAgent(llm), WriterAgent(llm),
            paper_metadata_provider=paper_metadata, event_sink=event_sink)
        state = await pipeline.run(input_data)
        await asyncio.to_thread(repo.update_research, state.research_id, state.workflow_status.value)
        if state.retrieved_passages:
            await asyncio.to_thread(repo.save_evidence, state.research_id, state.retrieved_passages)
        if state.final_report:
            await asyncio.to_thread(repo.save_report, state.research_id,
                                    state.final_report, state.final_summary or "")
    except Exception as exc:
        logger.error("Research job failed", extra={"research_id": input_data.research_id,
                     "error_type": type(exc).__name__})
        await asyncio.to_thread(repo.save_execution_event, input_data.research_id,
            AgentExecutionEvent(agent_name="ResearchPipeline", status="FAILED",
                timestamp=utcnow().isoformat(), error_type=type(exc).__name__))
        await asyncio.to_thread(repo.update_research, input_data.research_id, "FAILED")


@router.post("/start", response_model=ResearchStatusResponse, status_code=202)
async def start_research(input_data: ResearchStartInput, background: BackgroundTasks,
                         request: Request, _user: str = Depends(require_api_token)):
    documents = await run_in_threadpool(request.app.state.repository.list_documents, input_data.corpus_id)
    if not documents:
        raise HTTPException(status_code=422, detail="Selected corpus has no indexed papers")
    research_id = str(uuid4())
    job_input = input_data.model_copy(update={"research_id": research_id})
    record = await run_in_threadpool(request.app.state.repository.create_research,
        job_input.research_question, job_input.corpus_id, research_id)
    background.add_task(run_research_job, request, job_input)
    return ResearchStatusResponse(research_id=research_id, workflow_status="QUEUED",
        research_question=record.research_question, corpus_id=record.corpus_id,
        created_at=record.created_at.isoformat())


@router.get("/{research_id}/status")
def get_research_status(research_id: str, request: Request,
                        _user: str = Depends(require_api_token)):
    repo = request.app.state.repository
    record = repo.get_research(research_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Research session not found")
    executions = repo.list_execution_events(research_id)
    agent_events = []
    for index, item in enumerate(executions):
        duration = None
        if item.status == "RUNNING":
            terminal = next((candidate for candidate in executions[index + 1:]
                if candidate.agent_name == item.agent_name and candidate.status in {"COMPLETED", "FAILED"}), None)
            if terminal:
                duration = max(0.0, (terminal.started_at - item.started_at).total_seconds())
        agent_events.append({"agent_name": item.agent_name, "status": item.status,
            "timestamp": item.started_at.isoformat(), "duration_seconds": duration,
            "details": item.details or {}, "error": item.error_message})
    return {"research_id": record.research_id, "workflow_status": record.workflow_status,
            "research_question": record.research_question, "corpus_id": record.corpus_id,
            "created_at": record.created_at.isoformat(),
            "agents": agent_events}


@router.get("")
def research_history(request: Request, _user: str = Depends(require_api_token)):
    rows = request.app.state.repository.list_research()
    return [{"research_id": row.research_id, "research_question": row.research_question,
             "corpus_id": row.corpus_id, "workflow_status": row.workflow_status,
             "created_at": row.created_at.isoformat()} for row in rows]


@router.get("/{research_id}/evidence")
def research_evidence(research_id: str, request: Request,
                      _user: str = Depends(require_api_token)):
    record = request.app.state.repository.get_research(research_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Research session not found")
    return [{"passage_id": row.passage_id, "corpus_id": row.corpus_id,
             "paper_id": row.paper_id, "paper_title": row.paper_title,
             "authors": row.authors, "publication_year": row.publication_year,
             "doi": row.doi,
             "file_name": row.file_name, "page_number": row.page_number,
             "chunk_index": row.chunk_index, "start_offset": row.start_offset,
             "end_offset": row.end_offset, "text": row.text,
             "relevance_score": row.relevance_score}
            for row in request.app.state.repository.list_evidence(research_id)]

