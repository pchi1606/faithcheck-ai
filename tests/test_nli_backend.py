"""Release gate tests for the NLI backend's output normalization.

The real model is never loaded here: a fake ``transformers`` module is
injected into ``sys.modules`` so ``NLIScorer._load`` builds a canned
pipeline. This covers the pipeline output shape handling (flat list,
nested list, label casing, missing labels) deterministically and
offline. Added by the 2026-11-22 release testing framework (layer L3,
integration with a stubbed model backend).
"""
import sys
import types

import pytest

from faithcheckai.nli import NLIScorer


def _install_fake_transformers(monkeypatch, raw_output):
    calls = {}

    def fake_pipeline(task, model=None, top_k=None):
        calls["task"] = task
        calls["model"] = model

        def pipe(_pair):
            return raw_output

        return pipe

    module = types.ModuleType("transformers")
    module.pipeline = fake_pipeline
    monkeypatch.setitem(sys.modules, "transformers", module)
    return calls


def test_scorer_is_lazy_until_first_score(monkeypatch):
    _install_fake_transformers(monkeypatch, [])
    scorer = NLIScorer("org/model-x")
    assert scorer._pipe is None  # construction must not load/download


def test_flat_output_normalized_and_labels_lowercased(monkeypatch):
    _install_fake_transformers(
        monkeypatch,
        [
            {"label": "ENTAILMENT", "score": 0.7},
            {"label": "Neutral", "score": 0.2},
            {"label": "contradiction", "score": 0.1},
        ],
    )
    out = NLIScorer("org/model-x").score("premise", "hypothesis")
    assert out == {"entailment": 0.7, "neutral": 0.2, "contradiction": 0.1}


def test_nested_output_unwrapped(monkeypatch):
    _install_fake_transformers(
        monkeypatch,
        [[{"label": "entailment", "score": 0.3}, {"label": "contradiction", "score": 0.6}]],
    )
    out = NLIScorer("org/model-x").score("premise", "hypothesis")
    assert out["entailment"] == 0.3
    assert out["contradiction"] == 0.6
    assert out["neutral"] == 0.0  # missing label defaults to 0.0


def test_missing_transformers_raises_actionable_import_error(monkeypatch):
    # A None entry in sys.modules makes `from transformers import pipeline`
    # raise ImportError, simulating the base install without the [nli] extra.
    monkeypatch.setitem(sys.modules, "transformers", None)
    scorer = NLIScorer("org/model-x")
    with pytest.raises(ImportError, match=r"faithcheck-ai\[nli\]"):
        scorer.score("premise", "hypothesis")
