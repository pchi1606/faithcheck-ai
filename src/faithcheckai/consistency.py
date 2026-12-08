"""Self consistency checking: sample the model N times, measure agreement.

The score measures agreement between the samples, and nothing more.
The method's premise, from the SelfCheckGPT paper, is that factual
answers tend to converge across samples while fabricated content
tends to vary, so divergence flags samples worth inspecting. It
does not prove any sample unfaithful: samples covering different
aspects of the same source can diverge while every one of them is
faithful, and one sample's failure to entail another is not a
contradiction between them. This module quantifies agreement with
pairwise NLI entailment between samples (the mean over all ordered
pairs; an operationalization inspired by SelfCheckGPT, not an
implementation of its published scorers). The samples come from a
generator function the caller supplies; faithcheck-ai does not
generate text itself.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ConsistencyReport:
    """The result of one self consistency check.

    ``score`` is the mean pairwise entailment over the ordered
    pairs of samples, or ``None`` when no pair was compared (fewer
    than two samples). ``pair_count`` is the number of ordered
    pairs actually compared, and ``samples`` holds the drawn
    samples themselves so the score can be inspected against them.
    """

    score: float | None  # mean pairwise entailment, 0..1; None when pair_count == 0
    n_samples: int
    samples: list[str] = field(default_factory=list)
    pair_count: int = 0  # ordered pairs actually compared: n*(n-1), or 0 when n < 2

    @property
    def has_comparisons(self) -> bool:
        """True when the score rests on at least one pairwise comparison."""
        return self.pair_count > 0

    def summary(self) -> str:
        """Render the report as plain text for display.

        Returns the headline score line (or the no score line when
        no pair was compared) followed by one line per sample.
        """
        if self.score is None:
            headline = (
                f"Self-consistency: no score (no pairs compared) "
                f"over {self.n_samples} samples"
            )
        else:
            headline = (
                f"Self-consistency: {self.score:.0%} over {self.n_samples} samples"
            )
        lines = [headline]
        for i, s in enumerate(self.samples):
            lines.append(f"  sample {i + 1}: {s}")
        return "\n".join(lines)


def self_consistency(generate_fn, n: int = 5, scorer=None, model: str | None = None) -> ConsistencyReport:
    """Sample ``generate_fn`` n times and score pairwise answer agreement.

    Args:
        generate_fn: A callable with no arguments that returns one
            sampled answer string. Close over your prompt and
            sampling parameters, e.g.
            ``lambda: llm(prompt, temperature=0.7)``.
        n: Number of samples.
        scorer: Optional NLI scorer with a ``score(premise, hypothesis)`` method.
            Defaults to :class:`faithcheckai.nli.NLIScorer` (needs the ``nli`` extra).
        model: Optional Hugging Face NLI model id, used when
            ``scorer`` is not given.

    Returns a ConsistencyReport. Its ``pair_count`` is the number of
    ordered pairs actually compared (``n*(n-1)``). For ``n < 2`` it
    is 0 and ``score`` is ``None``: with no pair to compare, no
    agreement was measured, and ``None``, not a number, is the
    honest value (``has_comparisons`` is ``False`` exactly in that
    case). The score, when present, is a property of the sample
    collection as a whole, not of any single sample.
    """
    if n < 0:
        raise ValueError(f"n must be non-negative, got {n}")
    samples = [generate_fn() for _ in range(n)]
    if scorer is None:
        from .nli import NLIScorer

        scorer = NLIScorer(model)
    if n < 2:
        # No pair to compare: score is None (pair_count == 0 and
        # has_comparisons == False mark the case).
        return ConsistencyReport(score=None, n_samples=n, samples=samples, pair_count=0)

    total, count = 0.0, 0
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            total += scorer.score(samples[i], samples[j])["entailment"]
            count += 1
    return ConsistencyReport(
        score=total / count,
        n_samples=n,
        samples=samples,
        pair_count=count,
    )
