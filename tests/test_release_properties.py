"""Release gate property tests (Hypothesis) for the core logic of faithcheck-ai.

These complement the example based suite: they assert invariants that
must hold for *any* input, using the deterministic stub scorer, so no
model download is involved. Added by the 2026-11-22 release testing
framework (layer L2, property based tests).
"""
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from faithcheckai.claims import split_claims
from faithcheckai.consistency import self_consistency
from faithcheckai.faithfulness import check_faithfulness

from .stub import StubScorer

CTX = "The Eiffel Tower stands in Paris and opened in 1889."
SETTINGS = settings(max_examples=60, deadline=None)


class _ConstScorer:
    """Scorer returning a constant entailment/contradiction pair."""

    def __init__(self, entailment, contradiction=0.0):
        self.entailment = entailment
        self.contradiction = contradiction

    def score(self, premise, hypothesis):
        return {
            "entailment": self.entailment,
            "neutral": 0.0,
            "contradiction": self.contradiction,
        }


@SETTINGS
@given(st.text(max_size=300))
def test_split_claims_invariants(text):
    claims = split_claims(text)
    assert [c.index for c in claims] == list(range(len(claims)))
    assert all(c.text and c.text == c.text.strip() for c in claims)
    # Every claim's text appears in the stripped source, in order.
    pos = 0
    stripped = text.strip()
    for c in claims:
        found = stripped.find(c.text, pos)
        assert found >= pos
        pos = found + len(c.text)


@SETTINGS
@given(st.floats(min_value=0.0, max_value=1.0), st.integers(min_value=1, max_value=4))
def test_faithfulness_score_bounds_and_verdict_rule(entailment, n_claims):
    answer = " ".join(f"Claim number {i}." for i in range(n_claims))
    report = check_faithfulness(answer, CTX, scorer=_ConstScorer(entailment))
    assert report.n_total == n_claims
    assert report.score is not None and 0.0 <= report.score <= 1.0
    expected = "supported" if entailment >= 0.6 else "uncertain"
    assert all(c.verdict == expected for c in report.claims)
    assert report.score == (1.0 if expected == "supported" else 0.0)
    assert report.mean_entailment == pytest.approx(entailment)


@SETTINGS
@given(st.integers(min_value=0, max_value=8))
def test_consistency_pair_count_contract(n):
    report = self_consistency(lambda: "Paris.", n=n, scorer=StubScorer({}))
    assert report.pair_count == (n * (n - 1) if n >= 2 else 0)
    assert report.has_comparisons is (n >= 2)
    if n < 2:
        assert report.score is None
    else:
        assert report.score is not None and 0.0 <= report.score <= 1.0
    assert report.n_samples == n


@SETTINGS
@given(st.text(alphabet="ABC .!?", max_size=120))
def test_determinism_same_inputs_same_summary(text):
    scorer = StubScorer({})
    first = check_faithfulness(text, CTX, scorer=scorer).summary()
    second = check_faithfulness(text, CTX, scorer=scorer).summary()
    assert first == second
