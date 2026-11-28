import json

from config import Settings
from core.exceptions import ConfigurationError
from core.llm_client import LLMClient
from services.report_generator import to_markdown, to_pdf


def test_llm_client_requires_config_and_builds_framework_agent():
    try:
        LLMClient(Settings())
    except ConfigurationError:
        pass
    else:
        raise AssertionError("missing credentials must fail before any request")
    client = LLMClient(Settings(xai_api_key="placeholder", xai_model="configured-model"))
    agent = client.create_agent("TestAgent", "Do nothing.")
    assert agent.name == "TestAgent"


def test_report_exports_preserve_claim_citations_and_unsupported_text():
    report = {
        "research_question": "Does the intervention help?", "corpus_overview": "One source.",
        "introduction": "Corpus-only review.", "thematic_review": {"Outcomes": ["Some improvement [P1, p. 4]"]},
        "methodologies": [], "major_findings": [{"claim": "Some improvement", "citations": ["[P1, p. 4]"]}],
        "contradictions": [], "contradiction_analysis_complete": True,
        "research_gaps_and_limitations": [], "unsupported_claims_removed": ["Unverified statement"],
        "bibliography": [{"paper_id": "P1", "title": "Study", "authors": "A. Author",
                          "publication_year": 2024, "filename": "study.pdf"}],
    }
    markdown = to_markdown(report)
    assert "[P1, p. 4]" in markdown
    assert "Unverified statement" in markdown
    pdf_bytes = to_pdf(markdown)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 500

