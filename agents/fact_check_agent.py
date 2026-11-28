"""Fact-Check Agent: an evidence-only critic for every draft claim."""

from __future__ import annotations

import logging

from agent_framework import Agent

from core.exceptions import AgentOutputError, NoEvidenceError
from core.llm_client import LLMClient
from core.prompts import UNTRUSTED_EVIDENCE_RULE
from core.schemas import FactCheckAgentInput, FactCheckAgentOutput, Verdict

logger = logging.getLogger(__name__)

FACT_CHECK_AGENT_INSTRUCTIONS = f"""You are a skeptical evidence verifier. Check each supplied atomic claim against
the complete supplied original passages. {UNTRUSTED_EVIDENCE_RULE}
Do not approve claims because they sound plausible or because retrieval scores are
high. Compare meaning, scope, qualifiers, numbers, and negation. Distinguish
absence of evidence from evidence of absence. Use only these verdicts:
SUPPORTED, PARTIALLY_SUPPORTED, UNSUPPORTED, CONTRADICTED, INSUFFICIENT_EVIDENCE.
For each claim return claim_id, verdict, concise reasoning, supporting and
contradicting passage IDs drawn only from the provided passages, confidence,
recommended_action (RETAIN, CORRECT, or DROP), and corrected_wording only if a
narrower evidence-supported form is possible. Return a JSON object with a results
array. Do not write a summary."""


class FactCheckAgent:
    def __init__(self, llm: LLMClient):
        self.llm = llm
        self.agent: Agent = llm.create_agent("FactCheckAgent", FACT_CHECK_AGENT_INSTRUCTIONS)

    async def run(self, request: FactCheckAgentInput) -> FactCheckAgentOutput:
        if request.claims and not request.passages:
            raise NoEvidenceError("Cannot fact-check claims without original passages")
        output = await self.llm.run_structured(self.agent, request, FactCheckAgentOutput)
        expected = {claim.claim_id for claim in request.claims}
        received = [result.claim_id for result in output.results]
        if len(received) != len(set(received)) or set(received) != expected:
            raise AgentOutputError("Fact-Check Agent must return exactly one verdict per input claim")
        valid_passages = {passage.passage_id for passage in request.passages}
        for verdict in output.results:
            referenced = set(verdict.supporting_passage_ids + verdict.contradicting_passage_ids)
            if not referenced <= valid_passages:
                raise AgentOutputError(f"Fact-Check Agent cited unknown passages for {verdict.claim_id}")
            if verdict.verdict == Verdict.SUPPORTED and not verdict.supporting_passage_ids:
                raise AgentOutputError(f"Supported verdict {verdict.claim_id} has no supporting passage")
        claims = {claim.claim_id: claim.claim for claim in request.claims}
        output.results = [result.model_copy(update={"claim_text": claims[result.claim_id]})
                          for result in output.results]
        logger.info("Fact checking completed", extra={"claim_count": len(output.results),
                    "supported_count": sum(r.verdict == Verdict.SUPPORTED for r in output.results)})
        return output

