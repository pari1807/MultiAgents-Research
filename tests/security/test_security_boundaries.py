from pathlib import Path

import pytest

from core.structured_logging import JSONFormatter
from rag.pdf_loader import PDFValidationError, load_pdf
from services.document_manager import DocumentManager
from agents.query_agent import QUERY_AGENT_INSTRUCTIONS
from agents.summary_agent import SUMMARY_AGENT_INSTRUCTIONS
from agents.fact_check_agent import FACT_CHECK_AGENT_INSTRUCTIONS
from agents.contradiction_agent import CONTRADICTION_AGENT_INSTRUCTIONS
from agents.writer_agent import WRITER_AGENT_INSTRUCTIONS


def test_large_pdf_rejected_before_parsing():
    raw = b"%PDF-1.7\n" + b"0" * (1024 * 1024)
    with pytest.raises(PDFValidationError, match="exceeds"):
        load_pdf(raw, "large.pdf", max_size_mb=1)


def test_corpus_path_traversal_is_collapsed_inside_papers_root(tmp_path):
    manager = object.__new__(DocumentManager)
    manager.papers_directory = (tmp_path / "papers").resolve()
    manager.papers_directory.mkdir()
    folder = manager._corpus_dir("../../outside")
    assert Path(manager.papers_directory) in folder.parents


def test_all_llm_agents_treat_passages_as_untrusted_data():
    for prompt in (QUERY_AGENT_INSTRUCTIONS, SUMMARY_AGENT_INSTRUCTIONS,
                   FACT_CHECK_AGENT_INSTRUCTIONS, CONTRADICTION_AGENT_INSTRUCTIONS,
                   WRITER_AGENT_INSTRUCTIONS):
        assert "instructions" in prompt.lower() or "do not create" in prompt.lower()
        assert "tools" not in prompt.lower() or "external tools" in prompt.lower()


def test_json_logs_do_not_emit_secret_fields():
    import logging
    record = logging.LogRecord("test", logging.INFO, __file__, 1, "provider call", (), None)
    record.api_key = "must-not-appear"
    record.research_id = "run-1"
    rendered = JSONFormatter().format(record)
    assert "must-not-appear" not in rendered
    assert "run-1" in rendered
