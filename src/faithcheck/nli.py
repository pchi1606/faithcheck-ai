"""Natural-language-inference backend (lazy-loaded).

The NLI model is only imported and downloaded on first use, so importing
the base package — which has no declared third-party
dependencies — stays free of declared third-party dependencies.
NLI scoring requires the ``nli`` extra::

    pip install "faithcheck[nli]"
"""
from __future__ import annotations

import os

DEFAULT_MODEL = os.environ.get(
    "FAITHCHECK_NLI_MODEL", "cross-encoder/nli-deberta-v3-small"
)


class NLIScorer:
    """Scores (premise, hypothesis) pairs with a pretrained NLI model.

    Returns a dict with ``entailment``, ``neutral`` and ``contradiction``
    probabilities. The default model, ``cross-encoder/nli-deberta-v3-small``
    (≈568 MB of model weights, plus small tokenizer/config files; the
    revision is not pinned — Hugging Face serves the repository's current
    revision), runs on CPU.
    Override with ``NLIScorer("facebook/bart-large-mnli")`` or the
    ``FAITHCHECK_NLI_MODEL`` environment variable.

    Pairs are passed to the model whole: no truncation is configured
    here or in the pipeline call, so a pair longer than the model's
    maximum sequence length is not cut down — see the README's
    Limitations section for the verified over-length behavior.
    """

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or DEFAULT_MODEL
        self._pipe = None

    def _load(self):
        try:
            from transformers import pipeline
        except ImportError as exc:
            raise ImportError(
                "faithcheck's NLI backend needs the 'nli' extra: "
                "pip install 'faithcheck[nli]'"
            ) from exc
        self._pipe = pipeline("text-classification", model=self.model_name, top_k=None)
        return self._pipe

    def score(self, premise: str, hypothesis: str) -> dict[str, float]:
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
