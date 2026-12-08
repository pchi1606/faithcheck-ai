"""Long-input probe: what the built-in NLI backend does with over-length pairs.

NOT part of the test suite. Requires the NLI backend and the one-time
model download (or a warm cache)::

    pip install "faithcheck-ai[nli]"
    python benchmarks/long_input_probe.py

Background: ``NLIScorer`` configures no truncation, and neither does
the transformers pipeline as faithcheck-ai calls it, so a claim/context
pair longer than the model's maximum sequence length (512 tokens for
the default model) is passed to the model whole rather than cut down.
This probe makes that behavior reproducible. It shows token
ACCEPTANCE — the over-length tokens reach the model and change its
scores. It does not show capability: nothing here demonstrates that
scoring beyond the model's trained length is reliable or meaningful,
and scoring quality at those lengths is unvalidated.

Construction (deterministic, mirrors the probe recorded in
VALIDATION.md on 2026-11-11):

- Short pair: a short entailed premise and its hypothesis.
- Long pair (fact tail): the same premise padded with neutral filler
  sentences until the pair tokenizes to >= 1800 tokens, with one
  additional fact stated ONLY in the final sentence (the tail fact).
- Long pair (control tail): the same construction at a closely
  matched token length, but the final sentence is topically unrelated
  filler that carries NO answer to the tail-fact hypothesis.
- Truncated variant: the fact-tail premise's tokens are cut so the
  pair fits the model's 512-token budget (premise tokens truncated,
  decoded back to text, hypothesis untouched) and re-scored.

Printed: token counts; entailment for the main hypothesis scored
short / whole / truncated; and entailment for the tail-fact
hypothesis under all three tail conditions — fact tail present in
the full input, control tail in the full input, tail truncated away.

What the tail comparison shows, stated exactly: the tail-fact
score's ordering across the three conditions — highest with the
fact tail present, lowest with the tail truncated away, the matched
control in between — is consistent with the tail fact influencing
the score, i.e. with the tail reaching the scorer beyond the
512-token window. The separation is not clean for this input
pair: the matched control, whose tail carries no answer to the
claim, still scores well above the truncated variant — in this
probe, that mid-range control score shows the separation is not
clean for this input pair, and no claim is made about over-length
inputs as a class. Nothing stronger is claimed: in particular,
nothing here shows that scores computed beyond the model's trained
length are reliable or meaningful.

Recorded values from the original 2026-11-11 probe (a pair of the
same kind, tokenizing to 1821 tokens): entailment 0.831 fed whole,
0.965 manually truncated to 512 tokens, 0.996 for the short pair.
Exact values vary with the constructed pair and the served model
revision; compare the pattern, not the decimals.
"""
from __future__ import annotations

MODEL_MAX = 512
TARGET_TOKENS = 1800

SHORT_PREMISE = "The Eiffel Tower stands in Paris and opened in 1889."
HYPOTHESIS = "The Eiffel Tower is in Paris."
TAIL_SENTENCE = "In 1987, the engineer Marc Aubert installed a rotating beacon on the summit."
TAIL_HYPOTHESIS = "The beacon was installed in 1987."
# Control tail: topically unrelated filler. It answers nothing about
# the tail-fact hypothesis (no beacon, no 1987, no installation).
CONTROL_TAIL_SENTENCE = "A bakery on the corner opens early and often sells out of croissants by noon."

FILLER = [
    "The surrounding district is known for its wide avenues and cafes.",
    "Visitors arrive from every part of the world throughout the year.",
    "The river nearby carries tour boats from morning until late evening.",
    "Street vendors sell postcards and miniature souvenirs along the fences.",
    "The gardens below are planted with chestnut trees and lawns.",
    "On clear days the view from the top reaches far beyond the city.",
    "Maintenance crews repaint the structure on a regular multi-year cycle.",
    "Queues for the elevators form early, even in the quieter months.",
    "The monument appears on countless photographs taken by tourists.",
    "Local schools organize field trips to the site every spring.",
]


def pair_len(tokenizer, premise: str, hypothesis: str) -> int:
    return len(tokenizer(premise, hypothesis)["input_ids"])


def build_long_premise(tokenizer, tail_sentence: str) -> str:
    parts = [SHORT_PREMISE]
    i = 0
    while True:
        parts.append(FILLER[i % len(FILLER)])
        i += 1
        premise = " ".join(parts + [tail_sentence])
        if pair_len(tokenizer, premise, HYPOTHESIS) >= TARGET_TOKENS:
            return premise


def build_matched_control_premise(tokenizer, target_tokens: int) -> str:
    """Build the control-tail premise closest in pair length to the fact-tail one.

    Same construction (short premise + the same filler rotation +
    one final sentence), but the final sentence is the unrelated
    control tail. Filler sentences are added one at a time and the
    candidate whose pair length is closest to ``target_tokens`` —
    the fact-tail pair's length — is kept, so the two long inputs
    differ in the tail sentence, not materially in length.
    """
    parts = [SHORT_PREMISE]
    best = None
    best_gap = None
    i = 0
    while True:
        parts.append(FILLER[i % len(FILLER)])
        i += 1
        premise = " ".join(parts + [CONTROL_TAIL_SENTENCE])
        gap = abs(pair_len(tokenizer, premise, HYPOTHESIS) - target_tokens)
        if best_gap is None or gap < best_gap:
            best, best_gap = premise, gap
        if pair_len(tokenizer, premise, HYPOTHESIS) > target_tokens and gap > best_gap:
            return best


def truncate_premise(tokenizer, premise: str, hypothesis: str, budget: int = MODEL_MAX) -> str:
    """Cut premise tokens so the (premise, hypothesis) pair fits ``budget``.

    The pair encoding adds three special tokens around the two
    sequences ([CLS] premise [SEP] hypothesis [SEP]); the hypothesis
    is kept whole and the premise absorbs the entire cut.
    """
    hyp_ids = tokenizer(hypothesis, add_special_tokens=False)["input_ids"]
    allowance = budget - len(hyp_ids) - 3
    ids = tokenizer(premise, add_special_tokens=False)["input_ids"][:allowance]
    return tokenizer.decode(ids)


def main() -> None:
    from transformers import AutoTokenizer

    from faithcheckai.nli import DEFAULT_MODEL, NLIScorer

    tokenizer = AutoTokenizer.from_pretrained(DEFAULT_MODEL)
    scorer = NLIScorer()

    long_premise = build_long_premise(tokenizer, TAIL_SENTENCE)
    control_premise = build_matched_control_premise(
        tokenizer, pair_len(tokenizer, long_premise, HYPOTHESIS)
    )
    truncated_premise = truncate_premise(tokenizer, long_premise, HYPOTHESIS)

    def ent(premise: str, hypothesis: str) -> float:
        return scorer.score(premise, hypothesis)["entailment"]

    print(f"model: {DEFAULT_MODEL} (max sequence length {MODEL_MAX} tokens)")
    print(f"short pair tokens:       {pair_len(tokenizer, SHORT_PREMISE, HYPOTHESIS)}")
    print(f"long pair tokens (fact tail):    {pair_len(tokenizer, long_premise, HYPOTHESIS)}")
    print(f"long pair tokens (control tail): {pair_len(tokenizer, control_premise, HYPOTHESIS)}")
    print(f"truncated pair tokens:   {pair_len(tokenizer, truncated_premise, HYPOTHESIS)}")
    print()
    print(f"entailment, short pair:      {ent(SHORT_PREMISE, HYPOTHESIS):.3f}")
    print(f"entailment, long pair whole: {ent(long_premise, HYPOTHESIS):.3f}")
    print(f"entailment, long truncated:  {ent(truncated_premise, HYPOTHESIS):.3f}")
    print()
    print("tail fact (stated only in the final sentence of the fact-tail premise):")
    print(f"entailment, whole with fact tail:    {ent(long_premise, TAIL_HYPOTHESIS):.3f}")
    print(f"entailment, whole with control tail: {ent(control_premise, TAIL_HYPOTHESIS):.3f}")
    print(f"entailment, truncated (tail removed): {ent(truncated_premise, TAIL_HYPOTHESIS):.3f}")
    print()
    print("Reading: the tail-fact score's ordering across the three conditions")
    print("is consistent with the tail fact influencing the score — with the")
    print(f"tail reaching the scorer beyond the {MODEL_MAX}-token window. The")
    print("separation is not clean for this input pair: the matched control")
    print("tail, which carries no answer to the claim, still scores well")
    print("above the truncated variant. That is a statement about this")
    print("probe pair only; no claim is made about over-length inputs as a")
    print("class. Nothing here shows that scoring beyond the model's")
    print("trained length is reliable or meaningful.")


if __name__ == "__main__":
    main()
