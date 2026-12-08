from faithcheckai.faithfulness import check_faithfulness
from .stub import StubScorer

CTX = "The Eiffel Tower stands in Paris and opened in 1889."


def test_all_claims_supported():
    scorer = StubScorer(
        {
            (CTX, "The Eiffel Tower is in Paris."): 0.95,
            (CTX, "It opened in 1889."): 0.9,
        }
    )
    report = check_faithfulness(
        "The Eiffel Tower is in Paris. It opened in 1889.", CTX, scorer=scorer
    )
    assert report.score == 1.0
    assert report.n_supported == 2
    assert all(c.verdict == "supported" for c in report.claims)


def test_unsupported_claim_flagged():
    scorer = StubScorer(
        {
            (CTX, "The Eiffel Tower is in Paris."): 0.95,
            (CTX, "It was designed by Da Vinci."): 0.05,
        }
    )
    report = check_faithfulness(
        "The Eiffel Tower is in Paris. It was designed by Da Vinci.",
        CTX,
        scorer=scorer,
    )
    assert report.score == 0.5
    verdicts = [c.verdict for c in report.claims]
    assert verdicts == ["supported", "uncertain"]


def test_best_context_wins():
    ctx2 = "Da Vinci painted the Mona Lisa."
    scorer = StubScorer({(ctx2, "Da Vinci painted the Mona Lisa."): 0.92})
    report = check_faithfulness(
        "Da Vinci painted the Mona Lisa.", [CTX, ctx2], scorer=scorer
    )
    assert report.score == 1.0
    assert report.claims[0].best_context_index == 1


def test_empty_answer():
    report = check_faithfulness("", CTX, scorer=StubScorer({}))
    assert report.score is None  # no claims: no fraction to report, never 0.0
    assert report.n_total == 0
    assert report.claim_count == 0
    assert report.mean_entailment == 0.0


def test_empty_answer_summary_renders_no_number():
    report = check_faithfulness("", CTX, scorer=StubScorer({}))
    text = report.summary()
    assert "no score (no claims to check)" in text
    assert "%" not in text
    assert "0.0" not in text


def test_all_blank_claims_list_score_is_none():
    report = check_faithfulness(["", "   "], [CTX], scorer=StubScorer({}))
    assert report.score is None
    assert report.claim_count == 0


def test_pre_split_claims_list_used_verbatim():
    scorer = StubScorer(
        {
            (CTX, "The Eiffel Tower is in Paris"): 0.95,
            (CTX, "It opened in 1889"): 0.9,
        }
    )
    report = check_faithfulness(
        ["The Eiffel Tower is in Paris", "It opened in 1889"], [CTX], scorer=scorer
    )
    assert [c.text for c in report.claims] == [
        "The Eiffel Tower is in Paris",
        "It opened in 1889",
    ]
    assert report.score == 1.0


class _FullScorer:
    """Scorer returning full entailment/contradiction dicts per premise."""

    def __init__(self, scores):
        self.scores = scores

    def score(self, premise, hypothesis):
        return self.scores[premise]


def test_zero_entailment_high_contradiction_is_refuted():
    scorer = _FullScorer(
        {CTX: {"entailment": 0.0, "neutral": 0.0, "contradiction": 1.0}}
    )
    report = check_faithfulness(
        "The Eiffel Tower is in Berlin.", CTX, scorer=scorer
    )
    assert report.claims[0].verdict == "refuted"
    assert report.claims[0].contradiction == 1.0
    assert report.claims[0].entailment == 0.0


def test_zero_entailment_tie_first_context_wins():
    ctx2 = "The Eiffel Tower is in Paris."
    scorer = _FullScorer(
        {
            CTX: {"entailment": 0.0, "neutral": 0.1, "contradiction": 0.9},
            ctx2: {"entailment": 0.0, "neutral": 0.9, "contradiction": 0.1},
        }
    )
    report = check_faithfulness(
        "The Eiffel Tower is in Berlin.", [CTX, ctx2], scorer=scorer
    )
    assert report.claims[0].verdict == "refuted"
    assert report.claims[0].best_context_index == 0
    assert report.claims[0].contradiction == 0.9


def test_model_kwarg_selects_nli_model(monkeypatch):
    import faithcheckai.nli as nli_module

    seen = {}

    class FakeNLIScorer:
        def __init__(self, model_name=None):
            seen["model"] = model_name

        def score(self, premise, hypothesis):
            return {"entailment": 0.9, "neutral": 0.05, "contradiction": 0.05}

    monkeypatch.setattr(nli_module, "NLIScorer", FakeNLIScorer)
    report = check_faithfulness(
        "Paris is in France.", ["Paris is in France."], model="org/model-x"
    )
    assert seen["model"] == "org/model-x"
    assert report.score == 1.0
