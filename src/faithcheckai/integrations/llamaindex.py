"""LlamaIndex integration.

``make_faithfulness_evaluator`` returns a ``BaseEvaluator`` from
llama-index-core whose ``evaluate`` maps (response, contexts) onto
faithcheck-ai's report: score = fraction of supported claims,
passing = score >= threshold, feedback = the summary text. If the
response yields no claims, there is no fraction to report: the
result's ``score`` is ``None`` (passed through, never coerced to a
number) and ``passing`` is ``False``. llama-index-core is imported
lazily, only when the factory is called.
"""
from __future__ import annotations

from ..faithfulness import check_faithfulness


def make_faithfulness_evaluator(scorer=None, threshold: float = 1.0):
    """Build a LlamaIndex evaluator backed by the faithfulness check.

    Returns a ``BaseEvaluator`` whose ``evaluate`` runs
    ``check_faithfulness`` with the given ``scorer`` and reports
    the score, a passing flag (the score reaches ``threshold``),
    and the report summary as feedback. Raises ImportError when
    llama-index-core is not installed.
    """
    try:
        from llama_index.core.evaluation import BaseEvaluator, EvaluationResult
    except ImportError as exc:
        raise ImportError(
            "the LlamaIndex integration needs llama-index-core: "
            "pip install llama-index-core"
        ) from exc

    class FaithcheckaiFaithfulnessEvaluator(BaseEvaluator):
        """LlamaIndex evaluator backed by faithcheck-ai."""

        def __init__(self):
            """Create the evaluator (the factory supplies the scorer
            and threshold through the closure)."""
            super().__init__()

        # BaseEvaluator's prompt mixin: faithcheck-ai uses no prompts.
        def _get_prompts(self):
            """Return no prompts: this evaluator uses none."""
            return {}

        def _update_prompts(self, prompts_dict) -> None:
            """Accept and ignore prompt updates (none are used)."""
            return None

        @classmethod
        def class_name(cls) -> str:
            """Return the evaluator's registered class name."""
            return "FaithcheckaiFaithfulnessEvaluator"

        async def aevaluate(
            self,
            query: str | None = None,
            response: str | None = None,
            contexts: list[str] | None = None,
            reference: str | None = None,
            **kwargs,
        ) -> EvaluationResult:
            """Asynchronous form of evaluate: runs it and returns
            its EvaluationResult."""
            return self.evaluate(
                query=query, response=response, contexts=contexts, reference=reference
            )

        def evaluate(
            self,
            query: str | None = None,
            response: str | None = None,
            contexts: list[str] | None = None,
            reference: str | None = None,
            **kwargs,
        ) -> EvaluationResult:
            """Evaluate one response against its contexts.

            Returns an EvaluationResult carrying the faithfulness
            score (``None`` when the response yields no claims), the
            passing flag (score present and at or above the
            factory's threshold), and the report summary as
            feedback.
            """
            report = check_faithfulness(response or "", contexts or [], scorer=scorer)
            score = report.score  # None when the response yields no claims
            return EvaluationResult(
                query=query,
                response=response,
                contexts=contexts,
                passing=score is not None and score >= threshold,
                feedback=report.summary(),
                score=score,
            )

    return FaithcheckaiFaithfulnessEvaluator()
