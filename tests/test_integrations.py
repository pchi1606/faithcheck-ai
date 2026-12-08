from types import SimpleNamespace

from .stub import StubScorer
from faithcheckai.integrations.langchain import faithfulness_evaluator

CTX = "The Eiffel Tower stands in Paris and opened in 1889."


def test_langchain_evaluator_scores_run():
    scorer = StubScorer({(CTX, "The Eiffel Tower is in Paris."): 0.95})
    ev = faithfulness_evaluator(scorer=scorer)
    run = SimpleNamespace(outputs={"output": "The Eiffel Tower is in Paris."})
    example = SimpleNamespace(inputs={"contexts": [CTX]})
    result = ev(run, example)
    assert result["key"] == "faithfulness"
    assert result["score"] == 1.0
    assert "supported" in result["comment"]


def test_langchain_evaluator_custom_key_and_string_context():
    scorer = StubScorer({(CTX, "It was designed by Da Vinci."): 0.05})
    ev = faithfulness_evaluator(scorer=scorer, key="groundedness")
    run = SimpleNamespace(outputs={"answer": "It was designed by Da Vinci."})
    example = SimpleNamespace(inputs={"context": CTX})
    result = ev(run, example)
    assert result["key"] == "groundedness"
    assert result["score"] == 0.0


def test_langchain_evaluator_empty_answer_score_is_none():
    ev = faithfulness_evaluator(scorer=StubScorer({}))
    run = SimpleNamespace(outputs={"output": ""})
    example = SimpleNamespace(inputs={"contexts": [CTX]})
    result = ev(run, example)
    assert result["score"] is None  # no claims: passed through, never coerced
    assert "no claims to check" in result["comment"]


def test_llamaindex_evaluator_when_installed():
    import pytest

    pytest.importorskip("llama_index.core")
    from faithcheckai.integrations.llamaindex import make_faithfulness_evaluator

    scorer = StubScorer({(CTX, "The Eiffel Tower is in Paris."): 0.95})
    ev = make_faithfulness_evaluator(scorer=scorer)
    result = ev.evaluate(response="The Eiffel Tower is in Paris.", contexts=[CTX])
    assert result.score == 1.0
    assert result.passing is True


def test_llamaindex_evaluator_empty_response_score_is_none():
    import pytest

    pytest.importorskip("llama_index.core")
    from faithcheckai.integrations.llamaindex import make_faithfulness_evaluator

    ev = make_faithfulness_evaluator(scorer=StubScorer({}))
    result = ev.evaluate(response="", contexts=[CTX])
    assert result.score is None  # no claims: passed through, never coerced
    assert result.passing is False
