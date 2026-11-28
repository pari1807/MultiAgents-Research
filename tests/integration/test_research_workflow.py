import asyncio

from agents.writer_agent import WriterAgent
from core.schemas import (ContradictionReport, FactCheckAgentOutput, FactCheckResult,
    Passage, QueryPlan, ResearchClaim, ResearchStartInput, RetrievalAgentOutput,
    RetrievalResult, SubQuery, SummaryDraft, Verdict, WriterAgentOutput)
from orchestration.research_pipeline import ResearchPipeline


class FakeLLM:
    def create_agent(self, *_):
        return object()

    async def run_structured(self, _agent, _payload, output_model):
        return WriterAgentOutput(theme_order=["Evidence"])


class FakeQuery:
    async def run(self, *_):
        return QueryPlan(research_question="What did the study find?", sub_queries=[
            SubQuery(query_id="Q01", query="study findings", theme="Evidence", search_intent="findings")])


class FakeRetrieval:
    async def run(self, _):
        p = Passage(corpus_id="test", passage_id="P1_C1", paper_id="P1", paper_title="Study",
                    authors=["A. Author"], publication_year=2024, file_name="study.pdf",
                    page_number=1, chunk_index=1, start_offset=0, end_offset=30,
                    text="The paper reports an improvement.", relevance_score=0.9)
        return RetrievalAgentOutput(results=[RetrievalResult(query_id="Q01", passages=[p])])


class FakeSummary:
    async def run(self, _):
        claim = ResearchClaim(claim_id="C001", theme="Evidence", claim="The paper reports an improvement.",
                             claim_type="research_finding", source_passage_ids=["P1_C1"], confidence=0.9)
        return SummaryDraft(introduction="", themes=["Evidence"], claims=[claim])


class FakeCritics:
    active = 0
    max_active = 0

    async def start(self):
        FakeCritics.active += 1
        FakeCritics.max_active = max(FakeCritics.active, FakeCritics.max_active)
        await asyncio.sleep(0.01)
        FakeCritics.active -= 1


class FakeFact(FakeCritics):
    async def run(self, _):
        await self.start()
        return FactCheckAgentOutput(results=[FactCheckResult(
            claim_id="C001", verdict=Verdict.SUPPORTED, reasoning="Directly stated.",
            supporting_passage_ids=["P1_C1"], confidence=0.95, recommended_action="RETAIN")])


class FakeContradiction(FakeCritics):
    async def run(self, _):
        await self.start()
        return ContradictionReport(contradictions=[])


def test_framework_workflow_runs_and_fans_out_critic_agents_concurrently():
    FakeCritics.active = FakeCritics.max_active = 0
    fact, contradiction = FakeFact(), FakeContradiction()
    pipeline = ResearchPipeline(FakeQuery(), FakeRetrieval(), FakeSummary(), fact, contradiction,
                                WriterAgent(FakeLLM()))
    state = asyncio.run(pipeline.run(ResearchStartInput(
        research_question="What did the study find?", corpus_id="test")))
    assert state.workflow_status.value == "COMPLETED"
    assert state.final_report is not None
    assert len(state.final_report.major_findings) == 1
    assert FakeCritics.max_active == 2

