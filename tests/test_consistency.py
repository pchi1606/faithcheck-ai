import pytest

from faithcheckai.consistency import self_consistency
from .stub import StubScorer


def test_perfect_agreement():
    scorer = StubScorer({("Paris.", "Paris."): 1.0})
    report = self_consistency(lambda: "Paris.", n=3, scorer=scorer)
    assert report.score == 1.0
    assert report.n_samples == 3
    assert len(report.samples) == 3


def test_total_disagreement():
    answers = ["Paris.", "London.", "Berlin."]
    it = iter(answers * 10)
    scorer = StubScorer({})  # every pair scores 0.0 entailment
    report = self_consistency(lambda: next(it), n=3, scorer=scorer)
    assert report.score == 0.0


def test_single_sample():
    report = self_consistency(lambda: "Paris.", n=1, scorer=StubScorer({}))
    assert report.score is None  # no pair to compare: no measured agreement
    assert report.pair_count == 0
    assert report.has_comparisons is False


def test_pair_count_and_has_comparisons():
    scorer = StubScorer({("Paris.", "Paris."): 1.0})
    report = self_consistency(lambda: "Paris.", n=3, scorer=scorer)
    assert report.pair_count == 6  # 3 * 2 ordered pairs
    assert report.has_comparisons is True


def test_no_comparison_score_is_none():
    report = self_consistency(lambda: "Paris.", n=1, scorer=StubScorer({}))
    assert report.score is None  # no pair was compared: no number is reported
    assert report.pair_count == 0
    assert report.has_comparisons is False
    empty = self_consistency(lambda: "Paris.", n=0, scorer=StubScorer({}))
    assert empty.score is None
    assert empty.n_samples == 0
    assert empty.pair_count == 0
    assert empty.has_comparisons is False


def test_two_samples_score_is_a_measured_float():
    answers = iter(["Paris.", "London."])
    scorer = StubScorer(
        {("Paris.", "London."): 0.5, ("London.", "Paris."): 0.25}
    )
    report = self_consistency(lambda: next(answers), n=2, scorer=scorer)
    assert isinstance(report.score, float)
    assert report.score == 0.375  # mean of the two ordered pair entailments
    assert report.pair_count == 2  # 2 * 1 ordered pairs
    assert report.has_comparisons is True


def test_negative_n_raises_value_error():
    with pytest.raises(ValueError, match="non-negative"):
        self_consistency(lambda: "Paris.", n=-1, scorer=StubScorer({}))


def test_summary_no_comparison_renders_no_number():
    report = self_consistency(lambda: "Paris.", n=1, scorer=StubScorer({}))
    text = report.summary()
    assert "no score (no pairs compared)" in text
    assert "%" not in text.splitlines()[0]
