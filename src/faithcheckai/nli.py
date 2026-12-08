"""Natural language inference backend (loaded lazily).

The NLI model is only imported and downloaded on first use, so
importing the base package, which has no declared third party
dependencies, stays free of declared third party dependencies.
This backend serves the scorer based faithfulness path and the
self consistency check. NLI scoring requires the ``nli`` extra::

    pip install "faithcheck-ai[nli]"
"""
from __future__ import annotations

import os

DEFAULT_MODEL = os.environ.get(
    "FAITHCHECKAI_NLI_MODEL", "cross-encoder/nli-deberta-v3-small"
)


class NLIScorer:
    """Scores (premise, hypothesis) pairs with a pretrained NLI model.

    Returns a dict with ``entailment``, ``neutral`` and ``contradiction``
    probabilities. The default model, ``cross-encoder/nli-deberta-v3-small``
    (about 568 MB of model weights, plus small tokenizer and config
    files; the revision is not pinned, so Hugging Face serves the
    repository's current revision), runs on CPU.
    Override with ``NLIScorer("facebook/bart-large-mnli")`` or the
    ``FAITHCHECKAI_NLI_MODEL`` environment variable.

    Pairs are passed to the model whole: no truncation is configured
    here or in the pipeline call, so a pair longer than the model's
    maximum sequence length is not cut down. See the README's
    Limitations section for the verified behaviour on inputs that
    run past the model's length.
    """

    def __init__(self, model_name: str | None = None):
        """Create a scorer for ``model_name`` (the default model if
        none is given). The model itself loads on first use."""
        self.model_name = model_name or DEFAULT_MODEL
        self._pipe = None

    def _load(self):
        """Load the transformers pipeline on first use and return it.

        Raises ImportError with the install command when the
        transformers package is missing, since the backend cannot
        run without the ``nli`` extra.
        """
        try:
            from transformers import pipeline
        except ImportError as exc:
            raise ImportError(
                "faithcheck-ai's NLI backend needs the 'nli' extra: "
                "pip install 'faithcheck-ai[nli]'"
            ) from exc
        self._pipe = pipeline("text-classification", model=self.model_name, top_k=None)
        return self._pipe

    def score(self, premise: str, hypothesis: str) -> dict[str, float]:
        """Score one (premise, hypothesis) pair.

        Returns a dict with the ``entailment``, ``neutral`` and
        ``contradiction`` probabilities the model assigns to the
        pair; a label the model does not return counts as 0.0.
        """
        pipe = self._pipe or self._load()
        raw = pipe({"text": premise, "text_pair": hypothesis})
        # Normalize pipeline output shapes across transformers versions.
        if isinstance(raw, list) and raw and isinstance(raw[0], list):
            raw = raw[0]
        scores = {str(d["label"]).lower(): float(d["score"]) for d in raw}
        return {
            "entailment": scores.get("entailment", 0.0),
            "neutral": scores.get("neutral", 0.0),
            "contradiction": scores.get("contradiction", 0.0),
        }
