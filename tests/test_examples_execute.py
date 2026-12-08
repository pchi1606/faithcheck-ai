"""Release gate examples execute tests for faithcheckai.

The README's two documented quickstart examples are executed against
the deterministic stub scorer, with the stub returning the scores the
README documents for the default model, and the rendered summaries
must match the README's documented output blocks exactly. Added by
the 2026-11-22 release testing framework (layer L6, examples execute).
"""
import pytest

from faithcheckai import check_faithfulness, self_consistency

from .stub import StubScorer

CTX = "The Eiffel Tower stands in Paris and opened in 1889."


class _FullScorer:
    def __init__(self, scores):
        self.scores = scores

    def score(self, premise, hypothesis):
        return self.scores[premise]


def test_readme_quickstart_example_renders_documented_output():
    scorer = StubScorer(
        {
            (CTX, "The Eiffel Tower is in Paris."): 1.0,
            (CTX, "It was designed by Da Vinci."): 0.0,
        }
    )
    report = check_faithfulness(
        "The Eiffel Tower is in Paris. It was designed by Da Vinci.",
        [CTX],
        scorer=scorer,
    )
    assert report.summary() == (
        "Faithfulness: 50% (1/2 claims supported)\n"
        "Mean entailment: 0.50\n"
        "  [+] supported (ent=1.00) The Eiffel Tower is in Paris.\n"
        "  [?] uncertain (ent=0.00) It was designed by Da Vinci."
    )


def test_readme_refuted_example_renders_documented_output():
    scorer = _FullScorer(
        {CTX: {"entailment": 0.0, "neutral": 0.0002, "contradiction": 0.9998}}
    )
    report = check_faithfulness(
        "The Eiffel Tower is in Berlin.", [CTX], scorer=scorer
    )
    assert report.summary() == (
        "Faithfulness: 0% (0/1 claims supported)\n"
        "Mean entailment: 0.00\n"
        "  [-] refuted   (ent=0.00) The Eiffel Tower is in Berlin."
    )


def test_readme_consistency_example_shape():
    scorer = StubScorer({("A.", "A."): 1.0})
    report = self_consistency(lambda: "A.", n=5, scorer=scorer)
    assert report.score == 1.0
    assert report.pair_count == 20  # the README's documented default pair count


def test_cli_version_flag():
    from faithcheckai.cli import main

    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
