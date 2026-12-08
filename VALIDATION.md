# Validation: faithcheck-ai 0.1.0

This file records how the release build of faithcheck-ai 0.1.0
was validated: the environments, the commands and results for
the principal checks; some operational checks are summarized
rather than given as literal command lines. It ships in the
project repository. It is deliberately not included in the
source distribution: it is regenerated after each rebuild, so it
cannot sit inside the artifacts it describes (a file inside the
sdist cannot contain the sdist's own hash); the distribution
hashes are stated exactly in the final release asset manifest.

The test suite validates specified behavior, verdict logic, CLI
paths, report contracts, and installation from the built
artifacts. It does not measure detection accuracy or claim
splitting reliability; the RAGTruth script in `benchmarks/` is
the accuracy instrument for the scorer based pipeline, and its
figures describe a 75 per class balanced, successfully processed
stratified sample, not deployment performance. The judge path
has no completed benchmark run and no accuracy figure is claimed
for it (see the README's Validation section).

## Distribution artifacts

The distribution artifacts, built from the renamed tree on
2026-12-07, are:

- `faithcheck_ai-0.1.0-py3-none-any.whl`: sha256 `e279a3e6eb61ed11f77f105a2eefd69b0386b0032bc40102a1789ad7888b87d3`
- `faithcheck_ai-0.1.0.tar.gz`: sha256 `a461ebc40e12c775b9ccda71ae66fe9f241c041e11293057bf0109b5d969911f`

(Builds are not byte reproducible because the archives embed
build timestamps, so verification is against the retained
artifact copies in the author's release record and the final
release asset manifest, not against a rebuild.)

## Environments

| Purpose | Environment |
|---|---|
| Build + `twine check` | Python 3.12.3, build 1.7.0, twine 7.0.0 |
| Test suite, base | Python 3.12.3, pytest 9.2.0, hypothesis, no framework packages |
| Test suite, framework | Python 3.12.3, pytest 9.2.0, llama-index-core 0.14.25 |
| NLI backend runs | Python 3.12.3, transformers 5.24.0, torch 2.15.0+cpu, sentencepiece 0.2.3, pyarrow 26.0.1 |

Package metadata declares Python ≥3.9 (`requires-python`); every
run recorded here used Python 3.12.3, the only interpreter on the
validation machine, so the other versions in the declared range
are untested.

## Commands and results

Build and metadata check:

```bash
python -m build
twine check dist/*
```

`twine check` PASSED on both artifacts.

Test suite, run against the source tree and against the
installed artifacts:

- Source tree, base environment: **39 passed, 2 skipped**: the
  skipped tests are the LlamaIndex wrapper tests, which skip
  when `llama-index-core` is not installed.
- Installed wheel, base environment: **39 passed, 2 skipped**.
- Installed wheel, framework environment: **41 passed**.
- Installed sdist, base environment: **39 passed, 2 skipped**.

The suite includes the self consistency report contract: with
`n < 2` there are no pairs to compare, `score` is `None`,
`pair_count` is 0, and `has_comparisons` is `False`; with `n = 2`
the score is the measured mean over the 2 ordered pairs. It also
includes the parallel faithfulness report contract: an answer
yielding no claims reports `score` as `None` (never 0.0), pinned
via the API, the summary text ("no score (no claims to check)"),
the CLI text output, the CLI `--json` output (null), and both
framework wrappers (the LangSmith style evaluator passes `None`
through as its score; the LlamaIndex result carries `score=None`
with `passing=False`). It also pins the best passage boundary
case: a claim whose best passage has entailment exactly 0.0 and
contradiction at or above the refuted threshold is judged
refuted, with that passage's contradiction recorded. The judge
module's contracts are pinned against a stub transport: verdict
parsing (including the ground requirement for unsupported
claims), the consumed versus infrastructure attempt accounting,
the fleet failure breaker, served model drift as an error
result, and the rule that an error result is never a supported
result.

Import isolation, asserted inside the suite run itself. The
suite's `tests/conftest.py` carries an env gated check: when
`FAITHCHECKAI_INSTALLED_CHECK=1` is set, pytest asserts at
session start that the imported `faithcheckai` package resolves
inside site-packages, i.e. that the run exercises an installed
artifact, not the source tree, and prints the resolved path.
With the variable unset, the check changes nothing about the
run. For this build the installed runs above were executed
gated, the variable set, a copied `tests/` tree, the working
directory outside the source tree, against fresh installs of
each artifact:

```bash
pip install dist/faithcheck_ai-0.1.0-py3-none-any.whl   # or the sdist
cp -r tests/ <outside-tree directory>
cd <outside-tree directory>
FAITHCHECKAI_INSTALLED_CHECK=1 python -m pytest tests/
```

Determinism: the stub scorer pipeline produces byte identical
output across runs, and two CLI runs with the real default model
produced identical JSON (verified 2026-11-11 on the November
candidate; the code path is unchanged since, as the release
record's AST comparison shows).

## Benchmark runs

The RAGTruth benchmark ran twice for this release. The first
run (2026-11-22, on the November candidate build of this same
code line) is recorded in benchmarks/results/ (run note and
results file): on the seed 42 stratified sample it scored 150
of 150 responses with no errors and no empty responses, and
reported accuracy 0.54, balanced accuracy 0.54, precision
0.5208, recall 1.0, and F1 0.6849 for the hallucinated class,
with specificity 0.08 from the same counts (tp 75, fp 69, tn 6,
fn 0). The certification rerun for this build (2026-12-07,
recorded in the author's release record) executed against the
installed wheel in the NLI environment above: leg A reran the
seed 42 sample and reproduced the November counts exactly on
every field; leg B ran a fresh stratified sample (seed
20261207, 75 per class from the same test split; 9 of its 150
items also appear in the seed 42 sample) and reported accuracy
0.5067, balanced accuracy 0.5067, precision 0.5035, recall 0.96,
specificity 0.0533, and F1 0.6606 (tp 72, fp 71, tn 4, fn 3),
again 150 of 150 scored with no errors and no empty responses.
A pre run smoke check on this build reproduced the documented
quickstart scores (entailment 0.9956; contradiction 0.9998).
Both runs' figures describe their samples only.

## Model tested

Default NLI model: `cross-encoder/nli-deberta-v3-small`, Hugging
Face revision `fa2804872c3b4bd748f38c0185cc85775361e735` (the
revision served by Hugging Face and held in the local test cache
on 2026-11-11, and the revision the benchmark rerun resolved
offline from the same cache).

## Offline verification (2026-11-11, carried from the November record)

Run in the form:

```bash
unshare -n faithcheck-ai --answer "The Eiffel Tower is in Paris. It was designed by Da Vinci." \
    --context "The Eiffel Tower stands in Paris and opened in 1889."
```

The installed wheel's CLI ran a faithfulness check under
`unshare -n` (an empty network namespace, networking fully
disabled) using the already cached default model. It produced
the documented quickstart result, score 0.5, first claim
`supported` (entailment 0.9956), second claim `uncertain`, and
exited 0. This checks faithcheck-ai's own code path; generators
or scorers the caller supplies are the caller's code. The check
was run on the November candidate; the scorer based code path is
unchanged since (the release record's AST comparison), and the
2026-12-07 smoke run on this build reproduced the same two
scores (0.9956 and 0.9998) with networking enabled.

## NLI adapter verification (2026-11-11, carried from the November record)

The transformers pipeline returns its three labels sorted by
score, in an order that differs per input. `NLIScorer` maps the
output strictly by lowercased label name. On two probe pairs (one
clearly entailed, one clearly contradicted), the mapped output
matched the raw pipeline output on every label to <1e-9:

- Entailed pair: entailment 0.9956344962120056 was the maximum,
  as required.
- Contradicted pair: contradiction 0.9997674822807312 was the
  maximum.

## Long input behavior (2026-11-11, carried from the November record)

`NLIScorer` configures no truncation, and neither does the
transformers pipeline as called. Probed with the default model:
a claim and context pair tokenizing to 1821 tokens (model
maximum: 512) was preprocessed to a `[1, 1821]` tensor and
scored whole, the pipeline's preprocessed input length was 1821,
so the full sequence reached the model; the pair's entailment
(0.831) also differed from the same pair manually truncated to
512 tokens (0.965) and from the short pair (0.996). The
tokenizer logs the standard warning that the sequence exceeds
the model's maximum length. Scores on pairs longer than the
model's maximum length are outside the model's configured length
and are not covered by any other validation here.

Reproduction: `benchmarks/long_input_probe.py` rebuilds a pair
of this kind, an entailed pair padded past 1,800 tokens with a
fact stated only in the final sentence, and prints the token
counts, the whole / truncated to 512 / short entailments, and
the tail fact entailments under three tail conditions: fact tail
present in the full input, a token matched control tail of
unrelated filler in the full input, and the tail truncated away.
The two probes' recorded values, kept separate:

- Original probe (the 1,821 token pair above; main claim only,
  no tail comparison was run on this pair): entailment whole
  0.831, truncated to 512 tokens 0.965, short pair 0.996.
  Historical observation: this pair's exact input is not
  retained in these documents; the script rebuilds a pair of
  the same kind, the 1,802 token constructed pair below, not
  the original input.
- Script re-run (the script's own constructed pair, 1,802
  tokens): main claim: short 0.996, whole 0.615, truncated
  0.727. Tail only fact: 0.863 fed whole versus 0.040 truncated
  away. The matched control was added and run later the same
  day (2026-11-11), on the same constructed pair, fact tail and
  control tail inputs both tokenized to exactly 1,802 tokens:
  the tail only fact scored **0.863** with the fact tail
  present, **0.543** with the control tail, and **0.040**
  truncated away.

Stated exactly, the claim is: the ordering of the three scores,
fact tail highest, matched control in between, truncated lowest,
is consistent with the tail fact influencing the score, i.e.
with the tail reaching the scorer beyond the 512 token window.
The separation is not clean for this input pair: the matched
control's mid range score (0.543, against 0.863 with the fact
tail present and 0.040 truncated away) sits well above the
truncated score despite the control tail carrying no answer to
the claim. That is a statement about this probe pair only; no
stronger causal claim is made, and no claim is made about
inputs longer than the model's maximum length as a class.
Acceptance is not capability: feeding a pair whole and feeding
the same pair truncated to 512 tokens produced different scores;
in the 1,802 token re-run, the whole pair score (0.615) and the
truncated score (0.727) both differed from the short pair value
(0.996), the whole pair score by the larger amount, and nothing
in either probe shows scoring beyond the model's trained length
is reliable or meaningful.

## Preservation

Nothing is released yet: this file records the prep state of
2026-12-07. The validated tree stands in the author's repository
working tree; the commit and tag step of the release sequence
belongs to the release step itself, on the author's go ahead.
The preservation is planned, in this form: at release, the
tagged source tree will be published as a GitHub release for
v0.1.0. The built binaries, the wheel and sdist, will be
retained as assets attached to that GitHub release and as
copies in the author's retained release record. The final
release asset manifest (FINAL-RELEASE-MANIFEST.md), generated
against the tagged commit after the rebuild, recording that
commit's hash in the manifest itself, and authoritative for the
released artifact hashes and commit linkage, is held in the
author's retained release record and will likewise be attached
to the GitHub release as a release asset.

Two manifest files are involved: MANIFEST.md inside the tagged
source tree, and the final release asset manifest
(FINAL-RELEASE-MANIFEST.md). The final asset is generated
against the tagged commit after the rebuild, records that
commit's hash, and is authoritative for the released artifact
hashes and the commit linkage. The final release asset manifest
will record the test counts and environments from validation of
the rebuilt, tagged commit artifacts. The release sequence is:
the validated tree is committed and tagged v0.1.0; the release
artifacts are rebuilt from that tagged commit and revalidated
(test suite and `twine check`); the final manifest records
those rebuilt bytes and that commit: no candidate bytes built
before the commit are the released bytes.

Hashes are a check, not the archive. The set of artifacts the
release record will retain is named, concretely, in the final
release asset manifest (FINAL-RELEASE-MANIFEST.md): the built
wheel and sdist files themselves with their full SHA-256
hashes, the source state they were built from, the model
revision tested, and the suite counts. At release, the artifacts
and a copy of the manifest will go into the release record, so
the released bytes can be re-verified or re-supplied from the
record, not merely compared against a hash.
