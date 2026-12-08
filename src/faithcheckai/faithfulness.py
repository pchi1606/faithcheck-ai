"""Faithfulness checking with a scorer the caller supplies.

This module is the package's scorer based path: split the model's
answer into claims, then screen each claim against the retrieved
context with the supplied scorer (by default a natural language
inference model; see :mod:`faithcheckai.nli`). A claim the context
does not entail is a candidate hallucination. The benchmark run
reported in the README's Validation section measures this path.
The package's other faithfulness checker, the API backed LLM
judge in :mod:`faithcheckai.judge`, carries no accuracy figure:
the README states the position for both paths in one place.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .claims import Claim, split_claims

SUPPORTED_THRESHOLD = 0.6
REFUTED_THRESHOLD = 0.6


@dataclass
class ClaimResult:
    """The verdict record for one claim.

    Carries the claim's text and position, the entailment and
    contradiction scores of the single context passage the verdict
    rests on (``best_context_index`` names that passage), and the
    verdict itself: one of ``supported``, ``uncertain``, or
    ``refuted``.
    """

    text: str
    index: int
    entailment: float
    contradiction: float
    best_context_index: int
    verdict: str  # "supported" | "uncertain" | "refuted"


@dataclass
class FaithfulnessReport:
    """The result of one faithfulness check.

    ``score`` is the fraction of claims judged supported, or
    ``None`` when the answer yielded no claims: there is no
    fraction to report in that case. ``mean_entailment`` is the
    mean of the per claim winning entailment scores (0.0 when
    there are no claims), and ``claims`` holds one ClaimResult
    per claim, in answer order.
    """

    score: float | None  # fraction of claims judged "supported"; None when there are no claims
    mean_entailment: float
    claims: list[ClaimResult] = field(default_factory=list)

    @property
    def n_supported(self) -> int:
        """The number of claims judged supported."""
        return sum(1 for c in self.claims if c.verdict == "supported")

    @property
    def n_total(self) -> int:
        """The number of claims in the report."""
        return len(self.claims)

    @property
    def claim_count(self) -> int:
        """The number of claims in the report (same as ``n_total``)."""
        return len(self.claims)

    def summary(self) -> str:
        """Render the report as plain text for display.

        Returns the headline score line and the mean entailment,
        then one line per claim with its verdict mark and its
        winning entailment score. An answer with no claims renders
        as the no score line.
        """
        if not self.claims:
            return "Faithfulness: no score (no claims to check)"
        lines = [
            f"Faithfulness: {self.score:.0%} ({self.n_supported}/{self.n_total} claims supported)",
            f"Mean entailment: {self.mean_entailment:.2f}",
        ]
        for c in self.claims:
            mark = {"supported": "[+]", "uncertain": "[?]", "refuted": "[-]"}[c.verdict]
            lines.append(f"  {mark} {c.verdict:9s} (ent={c.entailment:.2f}) {c.text}")
        return "\n".join(lines)


def check_faithfulness(
    answer: str | list[str],
    contexts: str | list[str],
    scorer=None,
    supported_threshold: float = SUPPORTED_THRESHOLD,
    model: str | None = None,
) -> FaithfulnessReport:
    """Check whether each claim in ``answer`` is entailed by ``contexts``.

    Args:
        answer: The LLM generated text to verify, or a list of pre
            split claims (used verbatim, no sentence splitting
            applied).
        contexts: The retrieved or source text (a string or a list
            of strings).
        scorer: Optional NLI scorer with a ``score(premise, hypothesis)`` method.
            Defaults to :class:`faithcheckai.nli.NLIScorer` (needs the ``nli`` extra).
        supported_threshold: Minimum entailment probability to call a claim supported.
        model: Optional Hugging Face NLI model id, used when ``scorer`` is
            not given. Defaults to the ``FAITHCHECKAI_NLI_MODEL`` environment
            variable or the built in default model.

    Returns a FaithfulnessReport. Each claim is scored against
    every context passage and its verdict rests on the single
    passage with the highest entailment for that claim: supported
    when that entailment reaches ``supported_threshold``, refuted
    when that passage's contradiction reaches the fixed refuted
    threshold and exceeds its entailment, and uncertain otherwise.
    The report's ``score`` is the fraction of claims judged
    supported. If the answer yields no claims (an empty answer, or
    a claim list whose entries are all blank), there is no fraction
    to report and ``score`` is ``None``, detectable via ``n_total``
    or ``claim_count`` == 0, while ``mean_entailment`` is 0.0.
    """
    if isinstance(contexts, str):
        contexts = [contexts]
    if scorer is None:
        from .nli import NLIScorer

        scorer = NLIScorer(model)

    if isinstance(answer, list):
        claims = [Claim(text=c, index=i) for i, c in enumerate(answer) if c.strip()]
    else:
        claims = split_claims(answer)

    results: list[ClaimResult] = []
    for claim in claims:
        best_entailment, best_contra, best_j = 0.0, 0.0, 0
        scored = False
        for j, ctx in enumerate(contexts):
            s = scorer.score(ctx, claim.text)
            if not scored or s["entailment"] > best_entailment:
                best_entailment, best_contra, best_j = (
                    s["entailment"],
                    s["contradiction"],
                    j,
                )
                scored = True
        if best_entailment >= supported_threshold:
            verdict = "supported"
        elif best_contra >= REFUTED_THRESHOLD and best_contra > best_entailment:
            verdict = "refuted"
        else:
            verdict = "uncertain"
        results.append(
            ClaimResult(
                text=claim.text,
                index=claim.index,
                entailment=best_entailment,
                contradiction=best_contra,
                best_context_index=best_j,
                verdict=verdict,
            )
        )

    if results:
        score = sum(1 for r in results if r.verdict == "supported") / len(results)
        mean_ent = sum(r.entailment for r in results) / len(results)
    else:
        score, mean_ent = None, 0.0
    return FaithfulnessReport(score=score, mean_entailment=mean_ent, claims=results)
