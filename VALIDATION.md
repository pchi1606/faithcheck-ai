# Validation: faithcheck 0.1.0

This file records how the release-candidate build of faithcheck
0.1.0 was validated: the environments, the commands and results
for the principal checks; some operational checks are summarized
rather than given as literal command lines. It
ships in the project repository. It is deliberately not included in
the source distribution: it is regenerated after each rebuild, so
it cannot sit inside the artifacts it describes (a file inside the
sdist cannot contain the sdist's own hash); the distribution hashes
are stated exactly in the final release-asset manifest.

The test suite validates specified behavior, verdict logic, CLI
paths, report contracts, installation from the built artifacts. It
does not measure detection accuracy or claim-splitting reliability;
the RAGTruth script in `benchmarks/` is the accuracy instrument, and
no accuracy figure is claimed for this release. Any figures that
script reports describe a 75-per-class balanced,
successfully-processed stratified sample, not deployment
performance.

## Distribution artifacts

The distribution artifacts are `faithcheck-0.1.0-py3-none-any.whl`
and `faithcheck-0.1.0.tar.gz`. Their SHA-256 hashes are not printed
in this in-tree version of the validation file: they are recorded
in the final release-asset manifest and in the project's validation
record, both regenerated after the tagged rebuild (see
Preservation). Builds are not byte-reproducible (the archives
embed build timestamps), so verification is against the retained
artifact copies and the final manifest, not against a rebuild.

## Environments

| Purpose | Environment |
|---|---|
| Build + `twine check` | Python 3.12.3, build 1.6.1, twine 7.0.0 |
| Test suite, base | Python 3.12.3, pytest 9.2.0, no framework packages |
| Test suite, framework | Python 3.12.3, pytest 9.2.0, llama-index-core 0.14.25, langsmith 0.14.17 |
| NLI backend runs | Python 3.12.3, transformers 5.22.2, torch 2.15.0+cpu |

Package metadata declares Python ≥3.9 (`requires-python`); every
run recorded here used Python 3.12.3, no 3.9–3.11 interpreter was
available on the validation machine (checked 2026-11-11), so the
other versions in the declared range are untested.

## Commands and results

The results in this section are the validation of the candidate
build: this source state, validated before it is committed and
tagged. The artifacts rebuilt from the tagged commit are
revalidated with the same commands before release; those results
are recorded in the final release-asset manifest and in the
project's validation record.

Build and metadata check:

```bash
python -m build
twine check dist/*
```

`twine check` PASSED on both artifacts.

Test suite, run against the installed wheel in each test environment:

```bash
pip install dist/faithcheck-0.1.0-py3-none-any.whl
python -m pytest tests/
```

- Base environment: **27 passed, 2 skipped**: the skipped tests are
  the LlamaIndex-wrapper tests, which skip when `llama-index-core`
  is not installed.
- Framework environment: **29 passed**.

The suite includes the self-consistency report contract: with
`n < 2` there are no pairs to compare, `score` is `None`,
`pair_count` is 0, and `has_comparisons` is `False`; with `n = 2`
the score is the measured mean over the 2 ordered pairs. It also
includes the parallel faithfulness report contract: an answer
yielding no claims reports `score` as `None` (never 0.0), pinned
via the API, the summary text ("no score (no claims to check)"),
the CLI text output, the CLI `--json` output (null), and both
framework wrappers (the LangSmith-style evaluator passes `None`
through as its score; the LlamaIndex result carries `score=None`
with `passing=False`). The suite also pins the best-passage
boundary case: a claim whose best passage has entailment exactly
0.0 and contradiction at or above the refuted threshold is judged
refuted, with that passage's contradiction recorded.

Import isolation, asserted inside the suite run itself. The
suite's `tests/conftest.py` carries an env-gated check: when
`FAITHCHECK_INSTALLED_CHECK=1` is set, pytest asserts at session
start that the imported `faithcheck` package resolves inside
site-packages, i.e. that the run exercises an installed artifact,
not the source tree, and prints the resolved path. With the
variable unset, the check changes nothing about the run. For each
build the suite is run gated, the variable set, a copied
`tests/` tree, the working directory outside the source tree,
against fresh installs of each artifact:

```bash
pip install dist/faithcheck-0.1.0-py3-none-any.whl   # or the sdist
cp -r tests/ <outside-tree directory>
cd <outside-tree directory>
FAITHCHECK_INSTALLED_CHECK=1 python -m pytest tests/
```

- Wheel, base package set: **27 passed, 2 skipped**; the origin
  printed at session start:
  `.../fcbase3/lib/python3.12/site-packages/faithcheck/__init__.py`.
- Wheel, framework package set: **29 passed**; origin:
  `.../fcint/lib/python3.12/site-packages/faithcheck/__init__.py`.
- Sdist, base package set: **27 passed, 2 skipped**; origin: a
  fresh environment created from the sdist, the imported package
  resolving inside that environment's site-packages.

The same gated runs are repeated against the artifacts rebuilt
from the tagged commit before release; those results are recorded
in the final release-asset manifest and in the project's
validation record.

An ungated run in the wheel's base environment (variable unset)
also gives 27 passed, 2 skipped; the gate is inert when unset.

Test suite, run against the installed sdist in a fresh environment
(base package set, no framework packages):

```bash
pip install dist/faithcheck-0.1.0.tar.gz
python -m pytest tests/
```

- Sdist environment: **27 passed, 2 skipped**: the same two
  LlamaIndex-wrapper skips as the base environment. The sdist is
  also covered by a gated import-isolation run (see the
  import-isolation section above), so both artifacts, wheel and
  sdist, have an in-suite origin assertion on record.

Determinism (2026-11-11): the stub-scorer pipeline produces
byte-identical output across runs, and two CLI runs with the real
default model produced identical JSON. (Run form for the
repeated-output check: the installed CLI was invoked twice with
`--json` on the quickstart input and the two outputs compared.)

## Model tested

Default NLI model: `cross-encoder/nli-deberta-v3-small`, Hugging
Face revision `fa2804872c3b4bd748f38c0185cc85775361e735` (the
revision served by Hugging Face and held in the local test cache on
2026-11-11).

## Offline verification (2026-11-11)

Run in the form:

```bash
unshare -n faithcheck --answer "The Eiffel Tower is in Paris. It was designed by Da Vinci." \
    --context "The Eiffel Tower stands in Paris and opened in 1889."
```

The installed wheel's CLI ran a faithfulness check under
`unshare -n` (an empty network namespace, networking fully disabled)
using the already-cached default model. It produced the documented
quickstart result, score 0.5, first claim `supported` (entailment
0.9956), second claim `uncertain`, and exited 0. This checks
faithcheck's own code path; caller-supplied generators or scorers
are the caller's code.

## NLI adapter verification (2026-11-11)

The transformers pipeline returns its three labels sorted by score,
in an order that differs per input. `NLIScorer` maps the output
strictly by lowercased label name. (Run form: in the NLI
environment, the raw pipeline and `NLIScorer.score(...)` were both
called on the two probe pairs below and the resulting dictionaries
compared label by label.) On two probe pairs (one clearly
entailed, one clearly contradicted), the mapped output matched the
raw pipeline output on every label to <1e-9:

- Entailed pair: entailment 0.9956344962120056 was the maximum, as
  required.
- Contradicted pair: contradiction 0.9997674822807312 was the
  maximum.

## Long-input behavior (2026-11-11)

`NLIScorer` configures no truncation, and neither does the
transformers pipeline as called. Probed with the default model: a
claim/context pair tokenizing to 1821 tokens (model maximum: 512)
was preprocessed to a `[1, 1821]` tensor and scored whole, the
pipeline's preprocessed input length was 1821, so the full
sequence reached the model; the pair's entailment (0.831) also
differed from the same pair manually truncated to 512 tokens
(0.965) and from the short pair (0.996). The tokenizer logs the standard
warning that the sequence exceeds the model's maximum length.
Scores on over-length pairs are outside the model's configured
length and are not covered by any other validation here.

Reproduction: `benchmarks/long_input_probe.py` rebuilds a pair of
this kind, an entailed pair padded past 1,800 tokens with a fact
stated only in the final sentence, and prints the token counts,
the whole / truncated-to-512 / short entailments, and the
tail-fact entailments under three tail conditions: fact tail
present in the full input, a token-matched control tail of
unrelated filler in the full input, and the tail truncated away.
The two probes' recorded values, kept separate:

- Original probe (the 1,821-token pair above; main claim only,
  no tail comparison was run on this pair): entailment whole
  0.831, truncated to 512 tokens 0.965, short pair 0.996.
  Historical observation: this pair's exact input is not retained
  in these documents; the script rebuilds a pair of the same
  kind, the 1,802-token constructed pair below, not the
  original input.
- Script re-run (the script's own constructed pair, 1,802
  tokens): main claim: short 0.996, whole 0.615, truncated
  0.727. Tail-only fact: 0.863 fed whole versus 0.040 truncated
  away. The matched control was added and run later the same day
  (2026-11-11), on the same constructed pair, fact-tail and
  control-tail inputs both tokenized to exactly 1,802 tokens:
  the tail-only fact scored **0.863** with the fact tail
  present, **0.543** with the control tail, and **0.040**
  truncated away.
Stated exactly, the claim is: the ordering of the three scores,
fact tail highest, matched control in between, truncated lowest,
is consistent with the tail fact influencing the score, i.e. with
the tail reaching the scorer beyond the 512-token window. The
separation is not clean for this input pair: the matched
control's mid-range score (0.543, against 0.863 with the fact
tail present and 0.040 truncated away) sits well above the
truncated score despite the control tail carrying no answer to
the claim. That is a statement about this probe pair only; no
stronger causal claim is made, and no claim is made about
over-length inputs as a class.
Acceptance is not capability: feeding a pair whole and feeding
the same pair truncated to 512 tokens produced different scores,
in the 1,802-token re-run, the whole-pair score (0.615) and the
truncated score (0.727) both differed from the short-pair value
(0.996), the whole-pair score by the larger amount, and nothing
in either probe shows scoring beyond the model's trained length
is reliable or meaningful.

## Preservation

Nothing is released yet: no archive exists, and no DOI exists or is
claimed. The tagged commit's hash is recorded in the final
release-asset manifest and in the project's validation record
(a file kept outside this repository, alongside the release
record).
The preservation is planned, in this form: at release, the tagged
source tree will be published as a GitHub release for v0.1.0. The built binaries, the wheel and sdist, will be retained
as assets attached to that GitHub release and as copies in the
author's retained release record. The final release-asset manifest
(FINAL-RELEASE-MANIFEST.md), generated against the tagged commit
after the rebuild, recording that commit's hash in the manifest
itself, and authoritative for the released artifact hashes and
commit linkage, is held in the author's retained release record
and will likewise be attached to the GitHub release as a release
asset.

Two manifest files are involved: MANIFEST.md inside the tagged
source tree, and the final release-asset manifest
(FINAL-RELEASE-MANIFEST.md). The final asset is generated against
the tagged commit after the rebuild, records that commit's hash,
and is authoritative for the released artifact hashes and the
commit linkage. The final release-asset manifest will record the test counts and environments from validation of the rebuilt, tagged-commit artifacts. The release sequence is: the
validated tree is committed and tagged v0.1.0; the release artifacts
are rebuilt from that tagged commit and revalidated (test suite and
`twine check`); the final manifest records those rebuilt bytes and
that commit: no candidate bytes built before the commit are the
released bytes. For this candidate, the sequence stands at the
tagging step: the validated tree was placed under git and tagged
`v0.1.0` on 2026-11-22; the artifacts are then rebuilt from the
tagged commit and revalidated (test suite and `twine check`)
before release, and the final manifest records those rebuilt
bytes and that commit. The tagged commit's hash and the final build's
artifact hashes are recorded in the project's validation record
and in the final release-asset manifest. The release itself has
not been made.

Hashes are a check, not the archive. The set of
artifacts the release record will retain is named, concretely, in
the final release-asset manifest (FINAL-RELEASE-MANIFEST.md): the
built wheel and sdist files themselves with their full SHA-256
hashes, the source state they were built from, the model revision
tested, and the suite counts. At release, the artifacts and a copy
of the manifest will go into the release record, so the released
bytes can be re-verified or re-supplied from the record, not merely
compared against a hash.
