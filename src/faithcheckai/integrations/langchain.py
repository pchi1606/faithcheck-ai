"""LangChain and LangSmith integration.

LangSmith custom evaluators are plain callables with the signature
``evaluator(run, example) -> {"key": ..., "score": ...}``. This
module builds one from faithcheck-ai's faithfulness checker. No
LangChain import is required, so it works with any harness that
follows that contract (including
``langsmith.evaluate(..., evaluators=[...])``).

Expected shapes:
- ``run.outputs["output"]``: the generated answer text.
- ``example.inputs``: contexts under the key ``"contexts"``,
  ``"context"``, or ``"documents"``: a string or a list of context
  strings.

A missing value, an empty string, or an empty list is treated as
absent: an empty ``"output"`` falls through to ``"answer"``, and an
empty ``"contexts"`` falls through to ``"context"`` and then
``"documents"``. A string of whitespace only, or a list of empty
strings, counts as present.

The returned ``"score"`` is faithcheck-ai's faithfulness score, the
fraction of the answer's claims judged supported. If the answer
yields no claims, there is no fraction to report and ``"score"``
is ``None`` (passed through, never coerced to a number); the
``"comment"`` then reads "no score (no claims to check)".
"""
from __future__ import annotations

from ..faithfulness import check_faithfulness


def faithfulness_evaluator(scorer=None, key: str = "faithfulness"):
    """Return a LangSmith style evaluator scoring answer faithfulness.

    The returned callable takes ``(run, example)`` in the LangSmith
    custom evaluator shape and returns a dict with the ``key``, the
    faithfulness ``score`` (``None`` when the answer yields no
    claims), and a ``comment`` carrying the report summary. The
    ``scorer`` and ``key`` given here are used for every call.
    """

    def _evaluate(run, example):
        """Score one (run, example) pair in the LangSmith shape.

        Returns the dict described in faithfulness_evaluator: the
        key, the faithfulness score, and the summary as comment.
        """
        outputs = getattr(run, "outputs", None) or {}
        inputs = getattr(example, "inputs", None) or {}
        answer = outputs.get("output") or outputs.get("answer") or ""
        contexts = (
            inputs.get("contexts")
            or inputs.get("context")
            or inputs.get("documents")
            or []
        )
        report = check_faithfulness(answer, contexts, scorer=scorer)
        return {"key": key, "score": report.score, "comment": report.summary()}

    return _evaluate
