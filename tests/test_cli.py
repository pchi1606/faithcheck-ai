"""CLI pins for the faithfulness no claims contract.

An empty answer yields no claims, so there is no fraction to report:
the text output must print the "no claims to check" line (no number),
and --json must emit "score": null, never 0% / 0.0.
"""
import json

import faithcheckai.nli as nli_module
from faithcheckai.cli import main


class _FakeNLIScorer:
    """Stands in for NLIScorer; an empty answer never calls score()."""

    def __init__(self, model_name=None):
        self.model_name = model_name

    def score(self, premise, hypothesis):
        return {"entailment": 0.9, "neutral": 0.05, "contradiction": 0.05}


def _patch_scorer(monkeypatch):
    monkeypatch.setattr(nli_module, "NLIScorer", _FakeNLIScorer)


def test_cli_empty_answer_text(monkeypatch, capsys):
    _patch_scorer(monkeypatch)
    main(["--answer", "", "--context", "Some context."])
    out = capsys.readouterr().out
    assert "no score (no claims to check)" in out
    assert "%" not in out
    assert "0.0" not in out


def test_cli_json_claims_include_contradiction_and_best_context_index(
    monkeypatch, capsys
):
    _patch_scorer(monkeypatch)
    main(
        [
            "--answer",
            "The Eiffel Tower is in Paris.",
            "--context",
            "The Eiffel Tower stands in Paris.",
            "--json",
        ]
    )
    data = json.loads(capsys.readouterr().out)
    assert len(data["claims"]) == 1
    claim = data["claims"][0]
    assert claim["contradiction"] == 0.05
    assert claim["best_context_index"] == 0


def test_cli_empty_answer_json_score_is_null(monkeypatch, capsys):
    _patch_scorer(monkeypatch)
    main(["--answer", "", "--context", "Some context.", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert data["score"] is None
    assert data["claims"] == []
