import asyncio
from types import SimpleNamespace

import pytest

from agents.contradiction_agent import ContradictionAgent
from agents.fact_check_agent import FactCheckAgent
from agents.query_agent import QueryAgent
from core.exceptions import AgentOutputError
from core.schemas import (Contradiction, ContradictionPosition, ContradictionReport,
    FactCheckAgentInput, FactCheckAgentOutput, FactCheckResult, Passage, QueryPlan,
    ResearchClaim, SubQuery, Verdict)


class FakeLLM:
    def __init__(self, result):
        self.result = result

    async def run_structured(self, *_):
        return self.result


def passage(pid, paper_id):
    return Passage(corpus_id="c", passage_id=pid, paper_id=paper_id, paper_title=f"Paper {paper_id}",
                   authors=[], publication_year=None, file_name=f"{paper_id}.pdf", page_number=2,
                   chunk_index=1, start_offset=0, end_offset=20, text="Original research evidence.",
                   relevance_score=0.8)


def test_query_agent_normalizes_ids_and_does_not_answer():
    result = QueryPlan(research_question="wrong", sub_queries=[
        SubQuery(query_id="made-up", query="methods and outcomes", theme="Methods", search_intent="methods")])
    agent = object.__new__(QueryAgent)
    agent.llm = FakeLLM(result)
    agent.agent = object()
    agent.max_subqueries = 8
    plan = asyncio.run(agent.run("What outcomes are described?"))
    assert plan.sub_queries[0].query_id == "Q01"
    assert plan.research_question == "What outcomes are described?"


def test_fact_checker_rejects_missing_claim_verdict():
    claim = ResearchClaim(claim_id="C001", theme="T", claim="A sourced claim.", claim_type="finding",
                          source_passage_ids=["P1_C1"], confidence=0.5)
    agent = object.__new__(FactCheckAgent)
    agent.llm = FakeLLM(FactCheckAgentOutput(results=[]))
    agent.agent = object()
    with pytest.raises(AgentOutputError):
        asyncio.run(agent.run(FactCheckAgentInput(claims=[claim], passages=[passage("P1_C1", "P1")])))


def test_contradiction_agent_preserves_both_real_papers_and_pages():
    report = ContradictionReport(contradictions=[Contradiction(
        contradiction_id="CON1", theme="Results",
        position_a=ContradictionPosition(paper_id="P1", claim="Improvement observed.", passage_ids=["P1_C1"]),
        position_b=ContradictionPosition(paper_id="P2", claim="No improvement observed.", passage_ids=["P2_C1"]),
        disagreement_type="CONFLICTING_RESULTS")])
    agent = object.__new__(ContradictionAgent)
    agent.llm = FakeLLM(report)
    agent.agent = object()
    from core.schemas import ContradictionAgentInput
    result = asyncio.run(agent.run(ContradictionAgentInput(research_question="Does it improve?",
        claims=[], passages=[passage("P1_C1", "P1"), passage("P2_C1", "P2")])))
    assert result.contradictions[0].position_a.citations == ["[P1, p. 2]"]
    assert result.contradictions[0].position_b.citations == ["[P2, p. 2]"]
