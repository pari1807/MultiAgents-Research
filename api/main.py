from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.routes import documents, health, reports, research
from config import get_settings
from database.connection import build_engine, build_session_factory, initialize_database
from database.repository import Repository
from core.structured_logging import configure_logging
from rag.embedding_service import EmbeddingService
from rag.vector_store import VectorStore
from services.document_manager import DocumentManager


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    engine = build_engine(settings.database_url)
    initialize_database(engine)
    session_factory = build_session_factory(engine)
    repository = Repository(session_factory)
    vector_store = VectorStore(settings.chroma_persist_directory)
    embeddings = EmbeddingService(settings.embedding_model)
    app.state.settings = settings
    app.state.engine = engine
    app.state.repository = repository
    app.state.vector_store = vector_store
    app.state.document_manager = DocumentManager(repository, vector_store, embeddings,
                                                 settings=settings)
    yield
    engine.dispose()


app = FastAPI(title="Evidence-grounded Literature Review API", version="0.1.0",
              lifespan=lifespan)
app.include_router(health.router)
app.include_router(documents.router)
app.include_router(research.router)
app.include_router(reports.router)

