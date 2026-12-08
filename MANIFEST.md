# Retention manifest: faithcheck-ai 0.1.0 (release build, 2026-12-07)

This file lists the complete contents of the faithcheck-ai
0.1.0 release tree, the tree the release artifacts in the
author's release record were built from, with a SHA-256 for
every retained file. It ships in the project repository. It is
not a distribution artifact: MANIFEST.in does not include it in
the sdist, so it names the artifacts built from the tree without
sitting inside them.

Artifact identity: the release artifacts were built from this
tree on 2026-12-07 in the release prep commissioned that day.
The tree stands in the author's repository as a working tree
over the November 2026 history (HEAD 4a69a82); the prep made no
commit and no tag, and the commit and tag step of the release
sequence belongs to the release step itself, on the author's go
ahead, after which the final release asset manifest
(FINAL-RELEASE-MANIFEST.md, held in the author's release
record) is generated against the tagged commit. The
distribution artifacts built from this tree in the prep are:

- `faithcheck_ai-0.1.0-py3-none-any.whl`: sha256 `e279a3e6eb61ed11f77f105a2eefd69b0386b0032bc40102a1789ad7888b87d3`
- `faithcheck_ai-0.1.0.tar.gz`: sha256 `a461ebc40e12c775b9ccda71ae66fe9f241c041e11293057bf0109b5d969911f`

Builds are not byte reproducible (the archives embed build
timestamps), so the retained artifact copies in the author's
release record are the bytes of record; this manifest binds
those artifacts to the tree below.

## File inventory (the release tree)

| File | SHA-256 |
|---|---|
| `CITATION.cff` | 88bb6c80e5ea817c048c9dd97123613b2679c491798a368540ecf017afa4b090 |
| `LICENSE` | 80852837f4055588aa376aeee796e637755158c4dd25c5bfa575d10be1aedecb |
| `MANIFEST.in` | 993c0d683eb6aca4fb1c07c34db439f978a8aec14a04ba6dc43f8721ef2f53b1 |
| `README.md` | 2d1ba10ad44d7073506cf7fbc7b0fd52373a9e420f690218e10a067f30ecd646 |
| `VALIDATION.md` | 707be0ed9218dfe9bd08081d9fdf9ddca7958a35f31a19c9c2867d3ec036a81a |
| `benchmarks/long_input_probe.py` | 1bc530aaf5876a5ef0e6bba064c3d1325ef8ec062f977032c21b4e24086afdff |
| `benchmarks/ragtruth.py` | 17ef6a6e5c397511f0b7c037d1dd616e6c1e32f178c3e17a5eecff9a70535356 |
| `benchmarks/results/RUN-NOTE-2026-11-22.md` | f2e732b165f545412ffcb51b073ee580c4b0d372a4e0fcf7aca1fde4246715fc |
| `pyproject.toml` | c5a85894ab6f84f8322e93b3648a005a0eb565f1e16facb7560ebb2256f18439 |
| `src/faithcheck_ai.egg-info/PKG-INFO` | 92074256984d430b47ed92a8ad24cd9f60f15780d586c21539b477e88d806b42 |
| `src/faithcheck_ai.egg-info/SOURCES.txt` | be75a40f2d99085e2f0a7f7c25a512b610ba08de2c2ef69285bca419795b024b |
| `src/faithcheck_ai.egg-info/dependency_links.txt` | 01ba4719c80b6fe911b091a7c05124b64eeece964e09c058ef8f9805daca546b |
| `src/faithcheck_ai.egg-info/entry_points.txt` | dacb92e1f480ead501dbc751e85d7929992990b2b073bda764bbd497b35256f9 |
| `src/faithcheck_ai.egg-info/requires.txt` | 9fa9312ebdc5daf64bf75e0c47046841d96f2a3fb51e07c97ef2dbac4fc266ae |
| `src/faithcheck_ai.egg-info/top_level.txt` | 23529a66e44189822b44fb62739efab3ed3820d7dd2fa6936de137c93475f56f |
| `src/faithcheckai/__init__.py` | 6beb8dd02c3087dccc367453ce44f9c216917d79a802f85a9129d4c7affbf671 |
| `src/faithcheckai/claims.py` | e0e9eacbb7f8a0317b06b1ca8f177e3428cd748fc8fee11807cf736f32706703 |
| `src/faithcheckai/cli.py` | 8346c9384d83b01f79906d9f61bc8f77d871a68c763b1c170e26dd7170b372ae |
| `src/faithcheckai/consistency.py` | eae3931fc6c1968dd22f0aa92c960b0861ce3c6b34124e5e20eff8513b569efc |
| `src/faithcheckai/faithfulness.py` | 85efbc20dc1fb4030ef7cd3c8a445ead67b0ad94c9af44bfe14c1df9be1b74f0 |
| `src/faithcheckai/integrations/__init__.py` | 4069b35b53d6bd3de518090bb4398893412cafebd6144c7fa33ab24ee90ae7cf |
| `src/faithcheckai/integrations/langchain.py` | 50ec14ed888f1264fea934b971757c030f4f03accf9bfb6087e53429d339d419 |
| `src/faithcheckai/integrations/llamaindex.py` | b3765e6febb37bec9ab3601f7c89c42a0167598bbb1783f7d8aeadfde7948c41 |
| `src/faithcheckai/judge.py` | 927cb14f2c4fe901bcb2db871e04853407dbcafa9b29c0f3b5ecbdb8f992fbd5 |
| `src/faithcheckai/nli.py` | 855dac6f03d8aaa2098bffb4c4c4d13d991ebae827ec9b1362e6bd0d86f99fa7 |
| `tests/__init__.py` | e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 |
| `tests/conftest.py` | 3222c5f1a92ed193510fa40a4faae1937c0cfaac182f3cb24c1973207327e672 |
| `tests/stub.py` | bd9e8ea8bdf3c55e6b5ab2626cf9948fd00afb7d4be7239487472c314f7fb53c |
| `tests/test_claims.py` | b184cdfd015bac8d29b763341251bd87b0865219ec53c684857a215ab12b49db |
| `tests/test_cli.py` | 201e87cf64a08051c10947d2cf1e49750805f154d78ced605e9f254c7a3c59ce |
| `tests/test_consistency.py` | 8625bd450b420a995a6754978386d0adecd677f7ae01e2bb1dd10d2a7628c3ba |
| `tests/test_examples_execute.py` | cb1e137ff13948c5f09e218e6bd6473d05409458c54b23f71ebf402744f37ee8 |
| `tests/test_faithfulness.py` | f34c170e404201cd663abc67876c7cb0e4a63cd860f25209eac4c6fec16b7617 |
| `tests/test_integrations.py` | 3ce2f927fc876e1a037fbe21e20bc8e984a494ce727b2ba6f3cbc6ffcdf8127b |
| `tests/test_nli_backend.py` | ae85345b856aa2b1f6bf90efacd1b2573e00f62d12ea479af6a3143aad184bba |
| `tests/test_release_properties.py` | 0f1ee81c8ea4ca41f2d7f0235dafd0da24658e585e33d415368bffdc898f7d29 |

## Not retained in this tree

The following existed in the working tree at various points and
are excluded from the manifest by design (build artifacts,
caches, and scratch, regenerable or retained elsewhere):

- `dist/` (the built artifacts live in the release record; the
  November staging copies were superseded by this build)
- `src/faithcheckai/__pycache__/`, `tests/__pycache__/`,
  `benchmarks/__pycache__/`
- `benchmarks/results/ragtruth-results.json`,
  `benchmarks/results/ragtruth_test.parquet`
- `.coverage`, `.hypothesis/`, `.mypy_cache/`,
  `.pytest_cache/`, `.ruff_cache/`
- `MANIFEST.md` (this file lists its own contents by describing
  the tree; a file cannot carry its own final hash. The final
  release asset manifest covers it.)
