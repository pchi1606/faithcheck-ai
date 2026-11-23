# Retention manifest: faithcheck 0.1.0 (current build, 2026-11-22)

This manifest names the exact, checkable set of artifacts the
release record will retain for faithcheck 0.1.0: the built
distribution files themselves (not hashes alone), the source state
they were built from, the model revision tested, and the validation
counts. This file, as it sits in the source tree, is the in-tree
version of the manifest, not the final release-asset manifest. It
is regenerated after every rebuild that changes any listed hash. Nothing is released yet: no archive exists, and no DOI
exists or is claimed (see the README Citation section and
VALIDATION.md's Preservation section for the planned archiving
sequence). At release, the two distribution files below and the
final release-asset manifest will go into the release record
alongside the artifacts, so the released bytes can be re-verified
or re-supplied from the record. The final release-asset manifest
is a separate file, FINAL-RELEASE-MANIFEST.md, generated against
the tagged release commit after the rebuild, with that commit's
hash recorded in the manifest itself; it will also be attached to
the GitHub release as a release asset alongside the wheel and
sdist, so a public reader can obtain it from the release page.

## Distribution artifacts

The distribution artifacts are
`dist/faithcheck-0.1.0-py3-none-any.whl` and
`dist/faithcheck-0.1.0.tar.gz`, built from the tagged commit and
attached to the GitHub release at release time:

- `dist/faithcheck-0.1.0-py3-none-any.whl`: sha256 `d30a0d51e53b46b581c30a4a045d0663ea0c4f8fad48fde2a2805505cf286c92`
- `dist/faithcheck-0.1.0.tar.gz`: sha256 `bdf46bc6162196aa01e6e9cde304dd6199d28bdf46705be899f54fcc357cdd0e`

These bytes were rebuilt from the tagged commit (v0.1.0, commit
de24d869697171a6c01792cdfbfb2b972556f09f; the same hash is also
recorded in the final release-asset manifest and in the validation
record, a file kept outside this repository alongside the release
record) and revalidated. `twine check` PASSED on both artifacts
above. (In the tagged tree, this section names the artifacts
without hashes and points to the final release-asset manifest;
builds are not byte-reproducible because the archives embed build
timestamps, so verification is against the retained artifact
copies and the final manifest, not against a rebuild.)

## Source state

Three things are kept distinct in this manifest:

- **The tagged source**: the source state the release will be
  built from. For this candidate, the validated tree has been
  placed under git and tagged `v0.1.0`; the tagged commit
  (de24d869697171a6c01792cdfbfb2b972556f09f) is the tagged source,
  and its hash is recorded in the final release-asset manifest and
  in the validation record.
- **The final manifest**: a separate file,
  FINAL-RELEASE-MANIFEST.md, generated against that commit after
  the rebuild, recording that commit's hash in the manifest
  itself. It is held in the release record and will be attached
  to the GitHub release as a release asset alongside the wheel
  and sdist, so a public reader can obtain the final manifest
  from the release page and see which tagged commit it was
  generated against. The manifest inside the tagged source tree
  (this file) and the final release-asset manifest are two
  different files: the final asset is authoritative for the
  released artifact hashes and the commit linkage. The final
  release-asset manifest records the test counts and environments
  from validation of the rebuilt, tagged-commit artifacts.
- **The distribution bytes**: the built wheel and sdist; their
  SHA-256 hashes are recorded in the final release-asset manifest
  and in the project's validation record.

Release sequence: the validated tree is committed and tagged
`v0.1.0`; the wheel and sdist are then rebuilt from that tagged
commit and revalidated (test suite and `twine check`); the final
manifest then records those rebuilt bytes and that commit. No
bytes built before the commit are the released bytes.

The tagged source exists for this candidate: the validated
tree is committed and tagged `v0.1.0`. Under the release sequence
above, the distribution artifacts are rebuilt from that tagged
commit and revalidated (test suite and `twine check`), and the
final release-asset manifest records those rebuilt bytes and
the commit's hash. The per-file
SHA-256 hashes below
(paths relative to the repository root) identify the current
files: every shipped source file matches the tagged commit
exactly; VALIDATION.md and this manifest are regenerated
after each rebuild, and both are excluded from the sdist, so
the artifacts are unaffected by their regeneration:

- `README.md`: `36c8a21f2d9b1567acde92e55b8e3391a0cc5718d30eaa5e1ebdf577cc132d31`
- `VALIDATION.md`: `482f30edffa0dfb259f909dd3427081bc5b53710811a669fa930e244e82e0cfe`
- `pyproject.toml`: `40a38aaa6aec0220b0d88073f82a1cbff161cc2a5d093d81c32b447bcf627f82`
- `CITATION.cff`: `dafa6d1032d2b2dc95db3171ba039f9eaae5edafe4a6082496c38638e3becf62`
- `LICENSE`: `80852837f4055588aa376aeee796e637755158c4dd25c5bfa575d10be1aedecb`
- `MANIFEST.in`: `993c0d683eb6aca4fb1c07c34db439f978a8aec14a04ba6dc43f8721ef2f53b1`
- `.gitignore`: `3dbd6c77cc81661ca7de4fd04c34b94f1f4d70d89e3645bce60589492e9d51e7`
- `src/faithcheck/__init__.py`: `d44b0f549d13a96e336449e2950cedf235db4e448a7fbc4db7687bdc30dcb167`
- `src/faithcheck/claims.py`: `e02900798ebdfda2a6f86125f2fff526418ff7b8de120fc32c65d2ca8dfe70a3`
- `src/faithcheck/cli.py`: `2bfe637b4fb56ba9d918bb81429d0d083bb4bd64141eb4cd9ff82ce61627993a`
- `src/faithcheck/consistency.py`: `505df5f4bfb68c0dbf795be4e53c3fd243aac6622c4964429bd26cfdf4d57eac`
- `src/faithcheck/faithfulness.py`: `ced10e16ac4ae450fdf276d9e85c22cd1edea889a40646a17e019131895973a1`
- `src/faithcheck/nli.py`: `fa20ffb76e5086aad257a99f8e7abeaa089548902c6fbacc124f9e2805468fcf`
- `src/faithcheck/integrations/__init__.py`: `0b887ca77a9951cc95b796c0d611eb3ca18b7169ea9fd6d544e2bced91172263`
- `src/faithcheck/integrations/langchain.py`: `264f36287594735bfd804f25bd3f58706d523ef7ff2e54d8b12c8984a48f07f2`
- `src/faithcheck/integrations/llamaindex.py`: `84b72c97570aaf430de49744ba582af7e7a79866a33cc1b57a4a87a50069551e`
- `tests/__init__.py`: `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- `tests/conftest.py`: `e1a046e4f21aa55c8a82c8aa848e27dd497b8ec9a207f9f0e5600d55ff70a87c`
- `tests/stub.py`: `bd9e8ea8bdf3c55e6b5ab2626cf9948fd00afb7d4be7239487472c314f7fb53c`
- `tests/test_claims.py`: `1d85531cc539db3ddee4866c7389816bb3c79d02bc775ad9b98ef2dec4bb9649`
- `tests/test_cli.py`: `87841bf6018c8e8c635c66fcc194bfdd9eae438a9896d542a0daa8f0893301b3`
- `tests/test_consistency.py`: `128fe35bb340caa2c4b9c65e8e36293cba3a48a8c89e751b69b46031bb9ef882`
- `tests/test_faithfulness.py`: `c52d65126a5c44fb98cf23ab67ef67b586bca38617b6bfed4b8b496a0ac861ce`
- `tests/test_integrations.py`: `4af2b8c2cdccd18dd15bfe93275d89dd8561f119838f5028e6105968a61e5992`
- `benchmarks/long_input_probe.py`: `54e1660f41c3e399b793d8f485b5f8296d29893b01e5acd5dd2fa80ca4228754`
- `benchmarks/ragtruth.py`: `3b4a804826c5dba7e81a45eea5570e57bb950d8951e1a02577895ff0421871cc`

This file itself is not listed (a file cannot carry its own hash),
and, like VALIDATION.md, it is not included in the sdist.
VALIDATION.md's entry is the hash of the version of that file
current when this manifest was last regenerated.

## Model revision tested

Default NLI model `cross-encoder/nli-deberta-v3-small`, Hugging
Face revision `fa2804872c3b4bd748f38c0185cc85775361e735` (the
revision served by Hugging Face and held in the local test cache
on 2026-11-11).

## Validation counts for this build

Test suite run against the installed artifacts, Python 3.12.3
(gated import-isolation runs, 2026-11-22; see VALIDATION.md):

- Framework environment (llama-index-core, langsmith installed),
  wheel: **29 passed**.
- Base environment (no framework packages), wheel: **27 passed,
  2 skipped** (the LlamaIndex-wrapper tests skip when
  `llama-index-core` is not installed).
- Base environment, sdist in a fresh environment: **27 passed,
  2 skipped**.

The artifacts rebuilt from the tagged commit are revalidated
with the same suite before release; the counts from that
revalidation are recorded in the final release-asset manifest.
Full environments, commands, and results: VALIDATION.md.

## Preservation at release (planned)

Nothing is released yet; the preserved set will be split across two
stores, exactly:

- **GitHub release:** at release, the tagged source tree will be
  published as a GitHub release; the built wheel and sdist, and the
  final manifest, will be attached to that GitHub release as
  release assets.
- **Release record:** copies of the built wheel and sdist, plus a
  copy of the final manifest, retained in the author's retained
  release record, so the released bytes can be re-verified or
  re-supplied from the record.

The final release-asset manifest is the version regenerated against
the tagged commit, recording that commit's hash in the manifest
itself, and authoritative for the released artifact hashes and
commit linkage (see Source state above).

The source commit is the git commit of the validated tree tagged
`v0.1.0` (see Source state above); its hash is recorded in the
final release-asset manifest and in the validation record. The
per-file hashes in this manifest identify the current files, as
described there.

Rebuild rule: the README is the shipped long description, so any
README edit changes the artifact hashes. Any rebuild after
validation, for that reason or any other, re-runs the test suite
and `twine check` and regenerates this manifest before release. The
artifacts retained at release will be the release build's wheel, the
release build's sdist, and the final release-asset manifest
(FINAL-RELEASE-MANIFEST.md).
