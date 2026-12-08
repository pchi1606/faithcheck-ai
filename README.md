# faithcheck-ai

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Author:** Prabhu Rangaraju, data scientist since 2014; independent
researcher working on AI evaluation.
GitHub: pchi1606 · ORCID: 0009-0009-1861-1401.

Screen LLM outputs for ungrounded claims. Three checkers in one
package:

1. **Faithfulness checking (scorer based)**: split a generated
   answer into sentence level claims and score each one against
   the retrieved context with natural language inference (NLI): a
   sentence level NLI grounding check in the line of FActScore's
   decomposition approach and RAGAS's faithfulness metric. Built
   for evaluating retrieval augmented generation (RAG) pipelines.
   The base package, sentence splitting plus scoring logic driven
   by a scorer you supply, has no declared third party
   dependencies; NLI scoring requires the optional `[nli]` extra
   (which adds `transformers` + `torch` + `sentencepiece`, see
   Install).
2. **Self consistency checking**: call a generator function you
   supply `n` times (default 5, i.e. 20 ordered pairs) and measure
   agreement as the mean NLI entailment over all ordered pairs of
   the sampled answers. That mean pairwise entailment score is
   faithcheck-ai's own operationalization, inspired by
   SelfCheckGPT. faithcheck-ai does not generate text itself; it
   evaluates samples produced by your generator. What the agreement
   score means, exactly: it measures agreement between the samples,
   and nothing more. The method's premise, from the SelfCheckGPT
   paper, is that factual answers tend to converge across samples
   while fabricated content tends to vary, so divergence flags
   samples worth inspecting. It does not prove any sample
   unfaithful: samples covering different aspects of the same source
   can diverge while every one of them is faithful, and one sample's
   failure to entail another is not a contradiction between them.
   Agreement does not prove correctness either: the samples can
   agree and all be wrong. The agreement score is a property of the
   sample collection as a whole, not of any single sample; with
   `n < 2` there are no pairs to compare and the reported score is
   `None`, not a number.
3. **Faithfulness checking (LLM judge)**: an API backed checker
   that sends the context, the query, and the answer's sentence
   level claims to an LLM judge (the Gemini API, on a locked
   configuration) and collects a verdict for each claim, with a
   one line ground for every claim judged unsupported. This path
   uses the network and a Gemini API key; nothing about it runs
   locally. The package claims no accuracy figure for this path
   (see Validation).

One caution up front. On the RAGTruth benchmark, whose contexts
are long, the default scorer based pipeline flagged most faithful
responses: 69 of 75 faithful responses in one run and 71 of 75 in
the other (see Validation). The long contexts are the cause: per
claim entailment scores sit near zero against them, so most claims
land in the `uncertain` band and the response is flagged.
Performance on short passages has not been measured.

## What this is and is not

faithcheck-ai is not a new detection method. Claim level NLI
faithfulness checking is established practice. Sampling self
consistency is an established idea (SelfCheckGPT); the agreement
score faithcheck-ai computes from the samples is faithcheck-ai's
own operationalization of that idea, not one of its published
scorers. faithcheck-ai's faithfulness check is a sentence level NLI
grounding check in the line of FActScore's decomposition approach
and RAGAS's faithfulness metric (RAGAS, an evaluation framework,
includes a related faithfulness metric); its agreement check is
faithcheck-ai's own operationalization, inspired by SelfCheckGPT.
One deliberate simplification: where FActScore decomposes text into
atomic facts, faithcheck-ai splits the answer into sentence level
claims with a regular expression sentence splitter, a coarser unit,
traded for an implementation with no declared third party
dependencies in the base package. The same "inspired by, not an
implementation of" boundary applies to self consistency:
SelfCheckGPT's five published variants score each sentence of the
checked answer against the sampled passages, using BERTScore, a
question answering pipeline, an n-gram model, NLI (scoring by
contradiction probability), or LLM prompting. faithcheck-ai's score
differs from all five: a mean pairwise NLI entailment over ordered
pairs of whole samples, its own simpler operationalization. On
LLM-AggreFact, a document grounding fact checking benchmark,
detectors trained for the task outperform generic NLI models on
that benchmark, in that setting: in the MiniCheck paper (Tang et
al., EMNLP 2024, arXiv:2404.10774, Table 2), the detector trained
for the task MiniCheck-FT5 (MiniCheck is a detector trained for the
task, as is LettuceDetect, a trained token level detector) reaches
74.7 average balanced accuracy versus 61.4 for FT5-ANLI-L, an ANLI
trained model of the same family; both figures are LLM-AggreFact
averages across the benchmark's datasets, reported without per
dataset threshold tuning. Neither figure describes faithcheck-ai:
both are scores of document grounding fact checking systems on
that benchmark, included to contextualize the method class
faithcheck-ai belongs to, not a like for like scoreboard for this
package, and faithcheck-ai publishes no accuracy figure of its own
for any path except the benchmark runs described in Validation,
whose figures describe its sample only. The RAGTruth run in
`benchmarks/` (in the repository; not in the sdist) measures the
shipped scorer based pipeline's end task detection performance as
configured, on a 75 per class balanced, successfully processed
stratified sample; the figures describe that sample, not
deployment performance, and the default backend in isolation is
not measured by it.
faithcheck-ai's contribution is implementation and access: two
established checks from the evaluation literature, a sentence
level NLI faithfulness check in the line of FActScore and an
agreement check that is faithcheck-ai's own operationalization,
inspired by SelfCheckGPT, plus an API backed judge checker on a
locked configuration, all reference free (reference free = no
reference answer or ground truth labels are required; claims are
judged against the retrieved context, samples against each other)
in one package with a base install that has no declared third
party dependencies, behind a single pluggable scorer API, with
scoring that runs locally for the scorer based paths (see Install
for the network details), and output kept as an inspectable per
claim record: each claim is scored against every context passage,
its verdict is taken from the single passage with the highest
entailment score for that claim, and the record names that passage
(`best_context_index`). If two passages tie on entailment, the
earliest passage wins. On that passage: verdicts are tested in the
order given, with the default thresholds: a claim is `supported`
when entailment ≥ 0.6, and `refuted` when contradiction ≥ 0.6 and
greater than entailment, where `refuted` is a verdict local to
that selected passage (it records that the scorer returned a
contradiction score at or above the threshold for that passage);
anything else is `uncertain`. Because the verdict rests on that
one best entailment passage, a contradiction found in a different
passage does not change it; when passages disagree, read the per
claim record rather than the headline score alone. Note what that
record does and does not show: it explains the selected passage's
verdict, and the entailment and contradiction scores it stores are
that one passage's only. Conflicting evidence sitting in other
passages is not surfaced anywhere in the record; the other
passages' scores are discarded, not reported. The faithfulness
`score` is the fraction of the answer's sentence level claims
judged `supported`; an answer with no claims yields `score`
`None`, not 0.0: there is no fraction to report. Treat it as a
screening signal, not a verdict on truth.

## Install

```bash
pip install "faithcheck-ai[nli]"          # standard: includes the NLI backend
pip install faithcheck-ai                 # minimal base: no declared third party deps, bring your own scorer
pip install "faithcheck-ai[llamaindex]"   # optional: LlamaIndex integration
pip install "faithcheck-ai[langchain]"    # optional: LangSmith custom evaluator integration
```

Requires Python ≥3.9 by package metadata; the validation suite was
run on Python 3.12.3 (see Validation); other versions in the
declared range are untested.

Network use, in four separate claims: (1) the base package has no
declared third party dependencies and makes no network calls; (2)
with the `[nli]` extra (which pulls in `transformers` + `torch` +
`sentencepiece`), scoring runs locally, offline, after a one time
download of the default NLI model,
`cross-encoder/nli-deberta-v3-small` (about 568 MB of model
weights, plus small tokenizer and configuration files), on first
use, verified 2026-11-11 with networking disabled entirely (an
empty network namespace) and the model already cached: the
installed CLI ran a faithfulness check end to end and produced
the documented quickstart result; (3) that download is unpinned:
Hugging Face serves the current revision of that repository, and
the downloaded model is cached locally. The built in loading path
offers no way to pin a revision: `model=` takes a plain repository
name, and neither it nor `NLIScorer` has a revision argument. The
revision Hugging Face served for the default model on 2026-11-11,
the same revision held in the local test cache, is
`fa2804872c3b4bd748f38c0185cc85775361e735`. To pin a revision,
construct the pipeline yourself with `revision=` and wrap it in a
custom scorer (see API). (4) the judge path is the opposite: every
judge check sends the context and the claims to the Gemini API
and needs a Gemini API key (see API). Scope note: claims (1) to
(3) cover faithcheck-ai's own scorer based code only. The
functions you supply, the generator passed to `self_consistency`,
and any custom scorer, are your code, and faithcheck-ai cannot
speak for what they do: a generator that calls a hosted model API
will of course use the network.

## Quickstart

The first examples use the default NLI backend and need the
standard `[nli]` install (see Install); with the minimal base
install, pass your own scorer.

```python
from faithcheckai import check_faithfulness

report = check_faithfulness(
    answer="The Eiffel Tower is in Paris. It was designed by Da Vinci.",
    contexts=["The Eiffel Tower stands in Paris and opened in 1889."],
)
print(report.summary())
```

Output:

```
Faithfulness: 50% (1/2 claims supported)
Mean entailment: 0.50
  [+] supported (ent=1.00) The Eiffel Tower is in Paris.
  [?] uncertain (ent=0.00) It was designed by Da Vinci.
```

(Measured with the default model, `cross-encoder/nli-deberta-v3-small`;
exact scores vary with the model you plug in.)

With the default thresholds, each claim's verdict is taken from
the single passage with the highest entailment for that claim,
evaluated in this order:
`supported` when entailment ≥ 0.6; otherwise `refuted` when
contradiction ≥ 0.6 and greater than entailment on that passage;
otherwise `uncertain`. In the measured example below, the default
scorer assigns the selected passage a contradiction score of
0.9998, satisfying the documented `refuted` rule:

```python
report = check_faithfulness(
    answer="The Eiffel Tower is in Berlin.",
    contexts=["The Eiffel Tower stands in Paris and opened in 1889."],
)
print(report.summary())
```

```
Faithfulness: 0% (0/1 claims supported)
Mean entailment: 0.00
  [-] refuted   (ent=0.00) The Eiffel Tower is in Berlin.
```

Self consistency:

```python
from faithcheckai import self_consistency

# generate_fn is any callable with no arguments returning one sampled answer;
# close over your own model client and prompt (llm/prompt are yours):
report = self_consistency(lambda: llm(prompt, temperature=0.7), n=5)
print(report.score)  # agreement score, 0.0 to 1.0 (None if n < 2: no pairs compared)
```

The example rests on one assumption: the samples are repeated
generations for the same prompt from the same source, here, one
`llm` callable and one `prompt`, with the sampling settings
(temperature 0.7 above) chosen by the caller. The score measures
agreement among those samples only.

The judge path (needs a Gemini API key in the environment, see
API; every call uses the network):

```python
from faithcheckai.judge import check_with_judge

report = check_with_judge(
    answer="The Eiffel Tower is in Paris. It was designed by Da Vinci.",
    context="The Eiffel Tower stands in Paris and opened in 1889.",
    query="Where is the Eiffel Tower?",
)
print(report.summary())
```

The summary prints the share of claims the judge marked supported,
then one line per claim with its verdict and, for an unsupported
claim, the ground the judge gave. An API or infrastructure failure
never prints as a score: the report carries an `error` instead
(see API).

## CLI

```bash
faithcheck-ai --answer "The Eiffel Tower is in Paris." --context "The Eiffel Tower stands in Paris." --context "It opened in 1889."
faithcheck-ai --answer "..." --context "..." --json   # machine readable output
faithcheck-ai --answer "..." --context "..." --model "cross-encoder/nli-deberta-v3-base"
faithcheck-ai --judge --answer "..." --context "..." --query "..."   # judge mode: needs a Gemini API key
```

Note: the CLI covers faithfulness checking only, in both modes;
self consistency needs a generator you supply and is available
through the Python API (`self_consistency`). The CLI always uses
the default thresholds; threshold customization exists only in the
Python API (`supported_threshold`; the refuted threshold is
fixed). In judge mode the repeated `--context` values are joined
into one context block, `--model` selects the judge model id, and
`--api-key` may be repeated to give the key rotation list.

## API

- `check_faithfulness(answer, contexts, scorer=None, supported_threshold=0.6, model=None)` →
  `answer` may also be a list of pre split claims (used verbatim);
  a claim's `index` is its position in that list, so blank entries
  yield no claim but keep their position. `model=` selects the
  Hugging Face NLI model directly; the environment variable below
  or a custom `scorer` are the alternatives.
  `FaithfulnessReport(score, mean_entailment, claims)`. The
  aggregates are exactly: the faithfulness `score` is the fraction
  of the answer's sentence level claims judged `supported`:
  `score` = (number of claims with verdict `supported`) / (number
  of claims), and `mean_entailment` = the mean over claims of the
  winning passage's entailment (each claim contributes the
  entailment of the single passage its verdict rests on). With no
  claims, an empty answer, or a claim list whose entries are all
  blank, `score` is `None`: there is no fraction to report, and
  0.0 would falsely read as "every claim unsupported." The case is
  detectable from the report itself (`n_total` and `claim_count`
  are both 0); `mean_entailment` is 0.0, and `summary()` renders
  the case as "no score (no claims to check)" rather than a
  percentage. Each item in `claims` is a `ClaimResult(text, index,
  entailment, contradiction, best_context_index, verdict)`, the
  per claim audit record, where `best_context_index` identifies
  the context the verdict rests on. Each claim gets a verdict:
  `supported`, `uncertain`, or `refuted`.
- `self_consistency(generate_fn, n=5, scorer=None, model=None)` →
  `ConsistencyReport(score, n_samples, samples, pair_count)`,
  where `score` is a `float` when `pair_count > 0` and `None`
  when `pair_count == 0`. The agreement score, an informational
  agreement heuristic, and a property of the sample collection as
  a whole, not of any single sample, is the mean NLI entailment
  over all ordered pairs of distinct samples (sample A as
  premise, sample B as hypothesis), 20 ordered pairs at the
  default `n=5`: a score of 1.0 means the scorer returned its
  maximum entailment score (1.0) for every ordered pair; lower
  means it returned lower entailment scores for some pairs.
  Agreement does not prove correctness: samples can agree and all
  be wrong. A score exists only when at least one pair was
  compared, which requires `n ≥ 2`. `n` must not be negative: a
  negative `n` raises `ValueError`. With `n < 2` there is no pair
  to compare and the report's `score` is `None`, not a measured
  agreement and not a number: at `n = 1` the report holds the
  single drawn sample; at `n = 0` no samples are drawn at all and
  the report is empty. `summary()` renders the case as "no score
  (no pairs compared)" rather than a percentage. The case is
  detectable from the report itself: it exposes `n_samples`, a
  `pair_count` field holding the number of ordered pairs actually
  compared (`n·(n−1)`, 0 exactly when `score` is `None`), and a
  `has_comparisons` property (`pair_count > 0`). The samples are
  assumed to be drawn from the same prompt and the same source;
  faithcheck-ai cannot check this: the generator is your code, so
  holding the prompt and source fixed across draws is your
  responsibility.
- The judge: `faithcheckai.judge.check_with_judge(answer, context, query="")`
  and the `JudgeClient` class behind it. The answer is split into
  sentence level claims (or passed as a list of claims, used
  verbatim) and sent with the context and the query to the Gemini
  API in a single call, on the locked configuration: model
  `gemini-3.5-flash`, temperature 0, rubric v1 (the rubric text and
  its sha256 are in the module and in every result's provenance
  block). Returns a `JudgeReport`: `claims` carries one verdict
  per claim (`supported` or `unsupported`, with a one line ground
  for every unsupported claim), `score` is the fraction of claims
  judged supported (`None` when the answer yielded no claims), and
  `hallucinated` is True exactly when at least one claim is
  unsupported. Failure discipline: any API or infrastructure
  failure returns a report with `error` set and `hallucinated`
  and `score` both `None`; an error result is never a "supported"
  result and never raises. Keys: pass `api_keys` to `JudgeClient`
  (rotation across keys on HTTP 429/503 is part of the
  configuration), or set `FAITHCHECKAI_GEMINI_API_KEYS` (comma
  separated), `GEMINI_API_KEY`, or `GOOGLE_API_KEY`. A response
  whose served model identifier differs from the configured model
  is a configuration drift error result: the item is not scored.
- Verdict logic, per claim (the context with the highest
  entailment for that claim wins), evaluated in order:
  (1) `supported` when entailment ≥ `supported_threshold` (default 0.6);
  (2) `refuted` when contradiction ≥ the fixed refuted threshold
  (0.6) and contradiction > entailment,
  a verdict local to the selected passage: it records that the
  scorer returned a contradiction score at or above the threshold
  for the winning passage, not a judgment about the context as a
  whole;
  (3) otherwise `uncertain`.
- Bring your own scorer: any object with `score(premise, hypothesis)` returning
  `{"entailment": float, "neutral": float, "contradiction": float}`. The
  faithfulness path reads the `entailment` and `contradiction`
  keys; the consistency path reads `entailment` only.
  The 0.6 thresholds, the `supported_threshold` default and the
  fixed refuted threshold, are default, uncalibrated decision
  thresholds: calibrate them on your own data (see Limitations).
  They assume the returned values are probabilities in
  [0, 1] (the built in backend returns softmax probabilities).
  faithcheck-ai applies no normalization, clamping, or validation
  to a custom scorer's values: they are compared against the
  thresholds exactly as returned, so values out of range or
  otherwise invalid are the caller's responsibility. In this
  faithfulness path the scorer is always called in one direction:
  premise = a context passage, hypothesis = the claim. Boundary
  behavior, exactly as coded: the `refuted` test is strict
  (contradiction must be
  *greater than* entailment), so a tie never yields `refuted`: if
  entailment is also ≥ 0.6 the earlier `supported` test fires
  first, otherwise the claim is `uncertain`. An empty answer, or a
  claim list whose entries are all blank, yields an empty report:
  no claims, `score` `None`, `mean_entailment` 0.0. An empty
  contexts list scores no passage at all: every claim comes back
  `uncertain` with entailment and contradiction 0.0, and
  `best_context_index` 0 is then a placeholder default, not a real
  passage.
- Set the `FAITHCHECKAI_NLI_MODEL` environment variable to use a
  different Hugging Face NLI model. Precedence: an explicit
  `model=` argument beats the environment variable, which beats
  the built in default. The environment variable is read once,
  when the NLI backend module (`faithcheckai.nli`) is first
  imported, on first use.

## Integrations

- **LangChain / LangSmith:** `faithcheckai.integrations.langchain.faithfulness_evaluator()`
  returns a LangSmith style custom evaluator, a callable
  `(run, example) -> {"key", "score", "comment"}` that reads the
  answer from `run.outputs["output"]` (or `"answer"`) and the
  contexts from `example.inputs["contexts"]` (or `"context"`, or
  `"documents"`). A missing value, an empty string, or an empty
  list is treated as absent and the next key is tried; a string of
  whitespace only or a list of empty strings counts as present.
  The `"score"` passes faithcheck-ai's score through unchanged:
  `None` when the answer yields no claims.
- **LlamaIndex:** `faithcheckai.integrations.llamaindex.make_faithfulness_evaluator()`
  returns a llama-index-core `BaseEvaluator` whose
  `evaluate(response=..., contexts=[...])` returns an
  `EvaluationResult` with faithcheck-ai's score, a passing flag,
  and the summary as feedback. Install with
  `pip install "faithcheck-ai[llamaindex]"`. When the response
  yields no claims, the result's `score` is `None` and `passing`
  is `False`. For a response that does yield claims, `passing` is
  `True` exactly when the score, the fraction of the response's
  claims judged `supported`, is at or above the evaluator's
  threshold; the threshold is a `make_faithfulness_evaluator()`
  parameter defaulting to 1.0 (set it with the keyword form,
  `make_faithfulness_evaluator(threshold=...)`), so by default
  every claim must be supported for the result to pass.

Reproducible benchmark evaluation scripts against RAGTruth are
provided in the `benchmarks/` directory of the repository (not
included in the sdist).

## Limitations

- Every claim is scored against every context passage, so NLI
  calls grow with claims × contexts; there is no built in cap on
  the number or length of contexts. Long inputs, exactly as the
  built in backend behaves (verified 2026-11-11 with the default
  model on transformers 5.22.2; the constructed probe below is
  reproducible via `benchmarks/long_input_probe.py` (in the
  repository; not in the sdist), while the first probe is a
  historical observation whose exact input is not retained):
  faithcheck-ai configures no truncation, and neither does the
  transformers pipeline as called here, so in the two probes
  recorded below a claim and context pair longer than the model's
  512 token maximum sequence length was passed to the model whole,
  not truncated. The tokenizer logged a warning that the sequence
  exceeds the maximum length, and with the default model the call
  still returned scores. Token acceptance is not capability. Two
  probes were run on pairs longer than the model's maximum length;
  each is reported with its own token count and its own scores. In
  the first probe, a claim and context pair tokenizing to 1,821
  tokens scored entailment 0.831 fed whole, versus 0.965 for the
  same pair manually truncated to 512 tokens (the short pair scored
  0.996): in this probe, feeding the pair whole and feeding it
  truncated to 512 tokens produced different scores. The first
  probe is a historical observation: its exact input is not
  retained in these documents, and the script rebuilds a pair of
  the same kind, the second probe's 1,802 token constructed pair,
  not the original input. In the second probe, the constructed
  pair in `benchmarks/long_input_probe.py`, tokenizing to 1,802
  tokens, the main claim scored 0.615 fed whole and 0.727
  truncated to 512 tokens (that probe's short pair scored 0.996);
  and for a claim about a fact stated only in that pair's tail, a
  three way comparison scored the tail fact claim 0.863 with the
  tail fact present in the full input, 0.543 with a token matched
  control tail of unrelated filler in the full input, and 0.040
  with the tail truncated away, an ordering consistent with the
  tail fact influencing the score, i.e. with the tail reaching the
  scorer beyond the 512 token window. The separation is not clean
  for this second input pair: the matched control's mid range
  score, 0.543, against 0.863 with the fact tail present and 0.040
  with it truncated away, sits well above the truncated score even
  though the control tail carries no answer to the claim. The
  three numbers are an ordering consistent with the tail fact
  influencing the score for this pair, not a measurement of a tail
  effect, and no claim is made about inputs longer than the
  model's maximum length as a class. Neither probe shows that
  scoring beyond the model's trained length is reliable or
  meaningful, and scoring quality at those lengths is unvalidated.
  A different NLI model may instead raise an error. Keep pairs
  short: split long contexts into passages first.
- Claim splitting is sentence based; abbreviations (e.g. "U.S.")
  can split incorrectly, and a sentence beginning with a lower
  case letter is not recognised as a new sentence. A sentence
  whose terminal punctuation is followed by a closing quote,
  parenthesis, or bracket is likewise not split from the next
  sentence. Split critical claims yourself first.
- Claims are split and scored sentence by sentence, each on its
  own: a sentence whose support depends on neighboring sentences,
  through pronouns, ellipsis, or discourse connectives, is scored
  without that discourse context. This decontextualization is a
  limitation of the shipped design: support that only the
  surrounding sentences supply can be missed, and a verdict on
  such a sentence should be read with that in mind. Split or
  rewrite claims that lean on their neighbors first.
- NLI models are imperfect judges; treat scores as a screening
  signal, not ground truth. Calibrate thresholds on your own data.
- Self consistency scoring scales quadratically (N(N-1) NLI calls
  for N samples). On CPU, keep N small: N ≤ 5 is unmeasured
  practical guidance; no timing or memory study backs a specific
  bound, offered only because the call count grows quadratically.
- Claims are judged against single passages only; support is never
  combined across passages. A claim whose support is spread
  jointly over several passages, no one of them sufficient on its
  own, is scored on its best single passage and can come back
  `uncertain` even when the passages together fully support it.
- Verdicts rest on the single highest entailment context per
  claim: a contradiction found in a different passage does not
  override it. When passages disagree, read the per claim best
  context attribution rather than the headline score alone.
  Concrete case: with contexts "The drug was approved in 2019."
  and "The drug was never approved.", the claim "The drug was
  approved in 2019." is judged on the first passage alone,
  `supported`, if that passage's entailment score clears the
  default 0.6 threshold, and the flat contradiction sitting in the
  second passage changes nothing. The per claim record names the
  passage each verdict rests on; check it before trusting the
  headline score. But the record shows only the winning passage's
  scores: the conflicting evidence in the other passages is not
  surfaced in it, so the conflict itself leaves no trace in the
  output.
- The judge is itself an LLM. Its verdicts are a screening signal
  on the same footing as the NLI scores, not ground truth, and
  they depend on the served model: the configuration is locked and
  named in every result's provenance block, and a served model
  that differs from the configured one is an error result, not a
  score. The judge path also sends your context and claims to a
  third party API; do not send text you cannot share with that
  API.

## Validation

The test suite in `tests/` checks the covered code paths,
installation from the built artifacts, CLI error paths, the
documented verdict logic, the faithfulness no claims contract (an
answer yielding no claims reports `score` `None`, never 0.0, via
the API, the CLI text output, and `--json`, where it is null), the
self consistency no comparison contract (with `n < 2` the score
is `None` and `pair_count` is 0), and the judge's parsing, error,
and failure discipline contracts, against a deterministic stub
scorer and a stub transport; no suite test calls a live model or
a live API. Results, stated separately for each environment: in
the base environment the suite reports **39 passed and 2
skipped**, the LlamaIndex wrapper tests skip when
`llama-index-core` is not installed; with the optional framework
packages installed, the suite reports **41 passed**. The artifact
runs execute the suite from a copy of `tests/` outside the source
tree, with a check inside the suite itself (`tests/conftest.py`,
`FAITHCHECKAI_INSTALLED_CHECK=1`) asserting at session start that
the imported package resolves inside site-packages; per artifact
origins and counts are recorded in VALIDATION.md. Outputs repeat
identically in those tested environments: the stub scorer pipeline
produces byte identical output across runs, and two CLI runs with
the real default model produced identical JSON. The suite does
not measure detection accuracy or claim splitting reliability.

The RAGTruth benchmark script in `benchmarks/` (in the repository;
not in the sdist) measures one thing: the end task detection
performance (response level accuracy and balanced accuracy, with
precision, recall, and F1 for the hallucinated class from the same
counts) of the shipped scorer based pipeline as configured,
default backend, default thresholds, and sentence level splitting
included as part of that pipeline. Its prediction rule, stated
completely: a response is predicted hallucinated if and only if at
least one of its claims receives a verdict other than
`supported`; a response yielding no claims (faithcheck-ai score
`None`) is counted in the results under `empty_responses` and
predicted faithful under that mapping, its score recorded as null,
never as 0.0; responses that error are excluded from the scoring.
Any reported results include the attempted, errored, and empty
response counts alongside the successfully processed per class
counts. The figures it reports describe its sample, 75 per class,
balanced, successfully processed, drawn by stratified sampling,
not deployment performance. The script does not separately
validate claim splitting.

Two runs of that benchmark stand in the release record. The first
ran on 2026-11-22 against the November candidate build of this
same code line (the scorer based pipeline is unchanged since, in
code that affects scoring): on the seed 42 sample it scored 150 of
150 responses with no errors and no empty responses, and reported
accuracy 0.54, balanced accuracy 0.54, precision 0.52, recall
1.00, and F1 0.68 for the hallucinated class, with specificity
0.08 derived from the same counts: the screen caught every gold
hallucinated response in the sample and passed only 6 of the 75
gold faithful ones, because per claim entailment against
RAGTruth's long contexts sits near zero for the default model, so
most claims land in the `uncertain` band and the any claim not
supported rule flags the response. The second run is the
certification run on this release build, recorded in the release
record with the build's hashes: it reran the seed 42 sample and a
fresh stratified sample drawn with a different seed from the same
test split. On the seed 42 sample the certification run
reproduced the first run's counts exactly (accuracy 0.54, recall
1.00, specificity 0.08; 150 of 150 scored, no errors, no empty
responses). On the fresh sample (seed 20261207; 9 of its 150
items also appear in the seed 42 sample) it scored 150 of 150
with no errors and no empty responses, and reported accuracy
0.51, balanced accuracy 0.51, precision 0.50, recall 0.96, and F1
0.66, with specificity 0.05 derived from the same counts: the
same profile as the first run, a screen that flags nearly every
response on this benchmark's long contexts. Both runs' figures
describe their samples only. Read them accordingly: the seed 42
run is a reproduction of the November run, and the fresh sample
is the new evidence.

The judge path carries no accuracy figure. In a feasibility pilot
in November 2026, the locked judge configuration scored 121 of a
planned 150 RAGTruth items before a Gemini fleet outage exhausted
the attempt budgets on the remaining 29; on the scored subset the
point estimates (specificity 0.64, precision 0.73, recall 0.92)
cleared the pilot's pre registered bars, and the package does not
claim them: the unscored items are exactly the ones the outage
reached, a subset chosen by an outage is not a completed run, and
no completed judge benchmark stands behind this path. Treat judge
verdicts as an unmeasured screening signal.

## Citation

If you use faithcheck-ai in research, please cite it (see also [CITATION.cff](CITATION.cff)).
The URL in the block below is the release location:

```bibtex
@software{rangaraju_2026_faithcheckai,
  author  = {Rangaraju, Prabhu},
  title   = {faithcheck-ai},
  version = {0.1.0},
  year    = {2026},
  url     = {https://github.com/pchi1606/faithcheck-ai},
  license = {MIT}
}
```

Archiving (no DOI exists or is claimed): the tagged source tree is
published as a GitHub release. The built binaries, the wheel and
sdist, are retained as assets attached to that GitHub release and
as copies in the author's retained release record. The final
release asset manifest, regenerated against the tagged commit,
recording that commit's hash in the manifest itself, and
authoritative for the released artifact hashes and commit linkage,
is likewise attached to the GitHub release as a release asset,
with a copy in the author's retained release record. Two versions
of the manifest are involved: the manifest inside the tagged
source tree, and the final release asset manifest. The final
release asset manifest records the test counts and environments
from validation of the rebuilt, tagged commit artifacts. The
release sequence is: the validated tree is committed and tagged
v0.1.0; the release artifacts are rebuilt from that tagged commit
and revalidated (test suite and `twine check`); the final manifest
records those rebuilt bytes and that commit. No bytes built before
the commit are the released bytes. The exact artifacts the release
comprises, the built wheel and sdist, with their SHA-256 hashes,
are listed in the final release asset manifest
(FINAL-RELEASE-MANIFEST.md), which is held in the author's release
record and attached to the GitHub release; the PyPI uploads are
the same bytes as the GitHub release assets, so the final
manifest's hashes apply to both; [MANIFEST.md](MANIFEST.md) in
this repository is the in tree retention manifest, a different
file.

## License

The faithcheck-ai package is MIT licensed: see [LICENSE](LICENSE). The
default NLI model, `cross-encoder/nli-deberta-v3-small`, is a separate
artifact under the Apache License 2.0 (per its Hugging Face model card);
any other model you plug in carries its own license.

## Releasing

Releases are published from GitHub with trusted publishing. Each release carries provenance attestations that link the published files back to the source and the build. The next version will be the first release published this way.
