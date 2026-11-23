"""Stub scorer for tests: no model download required."""
from __future__ import annotations


class StubScorer:
    """Maps (premise, hypothesis) pairs to canned entailment scores."""

    def __init__(self, entailment_map: dict[tuple[str, str], float]):
        self.entailment_map = entailment_map

    def score(self, premise: str, hypothesis: str) -> dict[str, float]:
        e = self.entailment_map.get((premise, hypothesis), 0.0)
        return {"entailment": e, "neutral": 0.0, "contradiction": 0.0}
