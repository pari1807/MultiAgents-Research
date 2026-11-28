import asyncio

from core.schemas import (FactCheckResult, Passage, ResearchClaim, SummaryDraft,
                          Verdict, WriterAgentOutput)
from agents.writer_agent import WriterAgent


class FakeLLM:
    def create_agent(self, *_):
        return object()

    async def run_structured(self, _agent, _payload, output_model):
        return WriterAgentOutput(theme_order=["Evidence"])


def test_writer_includes_only_supported_claim_and_cites_real_page():
    claim = ResearchClaim(claim_id="C001", theme="Evidence", claim="The paper reports an improvement.",
                          claim_type="research_finding", source_passage_ids=["P1_C1"], confidence=0.9)
    dropped = ResearchClaim(claim_id="C002", theme="Evidence", claim="A second unsupported assertion.",
                           claim_type="research_finding", source_passage_ids=["P1_C1"], confidence=0.4)
    passage = Passage(corpus_id="corpus-a", passage_id="P1_C1", paper_id="P1", paper_title="Study",
                      authors=["A. Author"], publication_year=2024, file_name="study.pdf",
                      page_number=4, chunk_index=1, start_offset=0, end_offset=20,
                      text="The paper reports an improvement.", relevance_score=0.9)
    checks = [
        FactCheckResult(claim_id="C001", verdict=Verdict.SUPPORTED, reasoning="Directly stated.",
                        supporting_passage_ids=["P1_C1"], confidence=0.95, recommended_action="RETAIN"),
        FactCheckResult(claim_id="C002", verdict=Verdict.UNSUPPORTED, reasoning="Not supported.",
                        confidence=0.95, recommended_action="DROP"),
    ]
    report = asyncio.run(WriterAgent(FakeLLM()).run(
        "What did the study find?", "corpus-a", SummaryDraft(introduction="", themes=["Evidence"],
        claims=[claim, dropped]), checks, [], [passage]))
    assert len(report.major_findings) == 1
    assert report.major_findings[0].claim == claim.claim
    assert report.major_findings[0].citations == ["[P1, p. 4]"]
    assert report.unsupported_claims_removed == [dropped.claim]

