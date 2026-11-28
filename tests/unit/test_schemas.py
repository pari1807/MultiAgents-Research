import pytest
from pydantic import ValidationError

from core.schemas import QueryPlan
from core.state import ResearchState


def test_state_has_unique_id_and_immutable_passage_container():
    a = ResearchState(research_question="What did the corpus report?", corpus_id="c1")
    b = ResearchState(research_question="What did the corpus report?", corpus_id="c1")
    assert a.research_id != b.research_id
    assert isinstance(a.retrieved_passages, tuple)


def test_query_plan_rejects_unexpected_fields():
    with pytest.raises(ValidationError):
        QueryPlan.model_validate({"research_question": "question", "sub_queries": [],
                                  "answer": "untrusted finding"})

