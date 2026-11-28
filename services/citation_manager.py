"""Deterministic final gate for claim approval, corpus, passage, paper, and page links."""

from __future__ import annotations

from core.exceptions import AgentOutputError
from core.schemas import FactCheckResult, LiteratureReport, Passage, ResearchClaim, Verdict


def citation_for(passage: Passage) -> str:
    return f"[{passage.paper_id}, p. {passage.page_number}]"


class CitationManager:
    def validate(self, report: LiteratureReport, *, corpus_id: str,
                 passages: tuple[Passage, ...] | list[Passage],
                 approved_claims: list[ResearchClaim],
                 fact_checks: list[FactCheckResult]) -> LiteratureReport:
        passage_map = {p.passage_id: p for p in passages}
        checks = {r.claim_id: r for r in fact_checks}
        approved = {c.claim_id: c for c in approved_claims}
        for claim in report.major_findings:
            source_claim = approved.get(claim.claim_id)
            verdict = checks.get(claim.claim_id)
            if source_claim is None or verdict is None or verdict.verdict != Verdict.SUPPORTED:
                raise AgentOutputError(f"Report contains unapproved claim {claim.claim_id}")
            if verdict.recommended_action != "RETAIN":
                raise AgentOutputError(f"Fact-Check Agent did not approve retention of {claim.claim_id}")
            if claim.claim != source_claim.claim:
                raise AgentOutputError(f"Writer changed the verified wording for {claim.claim_id}")
            if not claim.passage_ids or not set(claim.passage_ids) <= passage_map.keys():
                raise AgentOutputError(f"Report claim {claim.claim_id} lacks valid passage references")
            cited = [passage_map[pid] for pid in claim.passage_ids]
            if any(p.corpus_id != corpus_id for p in cited):
                raise AgentOutputError(f"Report claim {claim.claim_id} cites a different corpus")
            if any(p.paper_id not in {c.paper_id for c in passages} for p in cited):
                raise AgentOutputError(f"Report claim {claim.claim_id} refers to an unknown source paper")
            expected = {citation_for(p) for p in cited}
            if set(claim.citations) != expected:
                raise AgentOutputError(f"Report claim {claim.claim_id} citations do not match stored pages")
        if set(report.major_findings[i].claim_id for i in range(len(report.major_findings))) != {
                c.claim_id for c in approved_claims}:
            raise AgentOutputError("The report must include all and only approved claims")
        for item in report.contradictions:
            for position in (item.position_a, item.position_b):
                if not set(position.passage_ids) <= passage_map.keys():
                    raise AgentOutputError("Contradiction contains an unknown passage ID")
                refs = [passage_map[pid] for pid in position.passage_ids]
                if any(p.corpus_id != corpus_id or p.paper_id != position.paper_id for p in refs):
                    raise AgentOutputError("Contradiction citation does not match its paper/corpus")
                if set(position.citations) != {citation_for(p) for p in refs}:
                    raise AgentOutputError("Contradiction page citations do not match stored passages")
        return report

