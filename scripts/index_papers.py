from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config import get_settings
from database.connection import build_engine, build_session_factory, initialize_database
from database.repository import Repository
from rag.embedding_service import EmbeddingService
from rag.vector_store import VectorStore
from services.document_manager import DocumentManager


def main() -> None:
    parser = argparse.ArgumentParser(description="Index PDF research papers into a corpus")
    parser.add_argument("corpus_id")
    parser.add_argument("pdfs", nargs="+", type=Path)
    args = parser.parse_args()
    settings = get_settings()
    engine = build_engine()
    initialize_database(engine)
    manager = DocumentManager(Repository(build_session_factory(engine)),
        VectorStore(settings.chroma_persist_directory), EmbeddingService(settings.embedding_model),
        settings=settings)
    for path in args.pdfs:
        record = manager.index_pdf(args.corpus_id, path.name, path.read_bytes())
        print(f"Indexed {record.filename}: {record.title} ({record.page_count} pages)")


if __name__ == "__main__":
    main()

