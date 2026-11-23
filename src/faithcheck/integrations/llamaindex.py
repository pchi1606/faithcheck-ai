"""LlamaIndex integration.

``make_faithfulness_evaluator`` returns a ``BaseEvaluator`` from
llama-index-core whose ``evaluate`` maps (response, contexts) onto
faithcheck's report: score = fraction of supported claims, passing =
score >= threshold, feedback = the human-readable summary. If the
response yields no claims, there is no fraction to report: the
result's ``score`` is ``None`` (passed through, never coerced to a
number) and ``passing`` is ``False``. llama-index-core is imported
lazily, only when the factory is called.
"""
from __future__ import annotations

from ..faithfulness import check_faithfulness


def make_faithfulness_evaluator(scorer=None, threshold: float = 1.0):
    try:
        from llama_index.core.evaluation import BaseEvaluator, EvaluationResult
    except ImportError as exc:
        raise ImportError(
            "the LlamaIndex integration needs llama-index-core: "
            "pip install llama-index-core"
        ) from exc

    class FaithcheckFaithfulnessEvaluator(BaseEvaluator):
        """LlamaIndex evaluator backed by faithcheck."""

        def __init__(self):
            super().__init__()

        # BaseEvaluator's prompt mixin: faithcheck uses no prompts.
        def _get_prompts(self):
            return {}

        def _update_prompts(self, prompts_dict) -> None:
            return None

        @classmethod
        def class_name(cls) -> str:
            return "FaithcheckFaithfulnessEvaluator"

        async def aevaluate(
            self,
            query: str | None = None,
            response: str | None = None,
            contexts: list[str] | None = None,
            reference: str | None = None,
            **kwargs,
        ) -> EvaluationResult:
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

    return FaithcheckFaithfulnessEvaluator()
