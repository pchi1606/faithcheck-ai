"""Response-level benchmark of faithcheck-ai on RAGTruth (test split).

INTERPRETATION CONTRACT — exactly what this script measures, as
implemented below:

- Dataset and version: ``wandb/RAGTruth-processed`` on Hugging Face
  (the processed version of RAGTruth, Wu et al., 2023;
  github.com/osunlp/RAGTruth is now maintained under a different org
  path), test split, the single parquet file at the URL in the code.
  The script does NOT pin a dataset commit hash: on first run it
  fetches that file from the dataset repo's ``main`` branch and
  caches it next to this script (``results/ragtruth_test.parquet``);
  later runs reuse the cache.
- Evaluation unit: one response. Each scored item is a single
  RAGTruth response scored against its single ``context`` field.
- Ground truth: the response's ``hallucination_labels_processed``
  field, parsed into a mapping of span type -> count. The gold label
  is "hallucinated" iff
  ``count("evident_conflict") + count("baseless_info") > 0``. Only
  those two span types count toward the gold positive; any other span
  types recorded in the field are ignored by this mapping.
- Prediction: ``check_faithfulness(response, [context])`` with the
  default NLI backend (``cross-encoder/nli-deberta-v3-small``) and
  package defaults (supported threshold 0.6). A response is predicted
  hallucinated iff at least one claim verdict is not ``supported`` —
  equivalently, predicted faithful iff every claim verdict is
  ``supported``. A response yielding no claims (e.g. an empty output)
  has no non-supported claim, so it is predicted faithful; its
  package score is ``None`` in that case, recorded as null in the
  per-item output, and the response is counted in the results under
  ``empty_responses``.
- Sampling: stratified by gold label, fixed seed 42 — positives and
  negatives are shuffled separately with that seed, the first 75 of
  each are taken (N=150), and the combined sample is shuffled again.
- What the figures describe: the reported metrics describe this
  sample only — a 75-per-class balanced, successfully-processed
  stratified sample. They are NOT deployment performance: the class
  balance is artificial (50/50 by construction, unlike real traffic),
  the sample is small, and responses that error are excluded.
- Aggregation: response-level counts over the responses that scored
  without error — accuracy, balanced accuracy (the mean of
  sensitivity and specificity for the hallucinated class), and
  precision / recall / F1 for the hallucinated class, all from the
  tp/fp/tn/fn confusion counts. Responses that raise during scoring
  are counted under ``errors``, listed per-item with the error text,
  and excluded from the confusion counts (``n_scored = N - errors``).
  The aggregate output retains the per-class counts (sampled and
  scored, by gold class) and the error count alongside the metrics.
  Reporting rule: any presentation of these results includes the
  attempted (``n_sampled``), errored (``errors``), and
  empty-response (``empty_responses``) counts alongside the
  successfully-processed per-class counts. Per-item records carry
  the id, gold label, prediction, and the
  report's score (fraction of supported claims; null when the
  response yielded no claims). The score is never averaged.

This is an untrained, generic-NLI baseline measurement, not a claim
of state-of-the-art detection. For reference, a task-trained
detector (LettuceDetect, arXiv:2502.17125) reports F1 79.22 on
RAGTruth.

Usage: pip install "faithcheck-ai[nli]" pyarrow && python benchmarks/ragtruth.py
Writes benchmarks/results/ragtruth-results.json.
"""
from __future__ import annotations

import ast
import io
import json
import random
import urllib.request
from pathlib import Path

URL = "https://huggingface.co/datasets/wandb/RAGTruth-processed/resolve/main/data/test-00000-of-00001.parquet"
N = 150
SEED = 42
OUT = Path(__file__).parent / "results" / "ragtruth-results.json"


def load_rows() -> list[dict]:
    import pyarrow.parquet as pq

    cache = Path(__file__).parent / "results" / "ragtruth_test.parquet"
    if not cache.exists():
        cache.write_bytes(urllib.request.urlopen(URL).read())
    t = pq.read_table(cache)
    rows = t.to_pylist()
    out = []
    for r in rows:
        raw = r["hallucination_labels_processed"]
        lab = ast.literal_eval(raw) if isinstance(raw, str) else dict(raw)
        gold_halluc = int(lab.get("evident_conflict", 0)) + int(lab.get("baseless_info", 0)) > 0
        out.append({"id": r["id"], "context": r["context"], "output": r["output"], "gold_hallucinated": gold_halluc})
    return out


def main() -> None:
    from faithcheckai import check_faithfulness
    from faithcheckai.nli import NLIScorer

    rows = load_rows()
    pos = [r for r in rows if r["gold_hallucinated"]]
    neg = [r for r in rows if not r["gold_hallucinated"]]
    rng = random.Random(SEED)
    rng.shuffle(pos)
    rng.shuffle(neg)
    sample = pos[: N // 2] + neg[: N - N // 2]
    rng.shuffle(sample)

    scorer = NLIScorer()
    tp = fp = tn = fn = errors = empty = 0
    per_item = []
    for r in sample:
        try:
            rep = check_faithfulness(r["output"], [r["context"]], scorer=scorer)
            pred_halluc = any(c.verdict != "supported" for c in rep.claims)
        except Exception as exc:  # count, never silently drop
            errors += 1
            per_item.append({"id": r["id"], "error": str(exc)[:200]})
            continue
        if not rep.claims:
            # No claims -> no non-supported claim -> predicted faithful
            # (see the contract in the module docstring). rep.score is
            # None here and is recorded as null, never as 0.0.
            empty += 1
        if pred_halluc and r["gold_hallucinated"]:
            tp += 1
        elif pred_halluc:
            fp += 1
        elif r["gold_hallucinated"]:
            fn += 1
        else:
            tn += 1
        per_item.append({"id": r["id"], "gold": r["gold_hallucinated"], "pred": pred_halluc, "score": rep.score})

    n_scored = tp + fp + tn + fn
    acc = (tp + tn) / n_scored if n_scored else 0.0
    tpr = tp / (tp + fn) if (tp + fn) else 0.0
    tnr = tn / (tn + fp) if (tn + fp) else 0.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    f1 = 2 * prec * tpr / (prec + tpr) if (prec + tpr) else 0.0
    results = {
        "dataset": "wandb/RAGTruth-processed test split (RAGTruth)",
        "sample_note": (
            "Figures describe a 75-per-class balanced, successfully-processed "
            "stratified sample (seed 42) — not deployment performance."
        ),
        "n_sampled": len(sample),
        "sampled_per_class": {
            "hallucinated": sum(1 for r in sample if r["gold_hallucinated"]),
            "faithful": sum(1 for r in sample if not r["gold_hallucinated"]),
        },
        "n_scored": n_scored,
        "scored_per_class": {"hallucinated": tp + fn, "faithful": tn + fp},
        "errors": errors,
        "empty_responses": empty,
        "seed": SEED,
        "model": "cross-encoder/nli-deberta-v3-small (package default)",
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "accuracy": round(acc, 4),
        "balanced_accuracy": round((tpr + tnr) / 2, 4),
        "precision_hallucinated": round(prec, 4),
        "recall_hallucinated": round(tpr, 4),
        "f1_hallucinated": round(f1, 4),
        "per_item": per_item,
    }
    OUT.write_text(json.dumps(results, indent=2))
    print(json.dumps({k: v for k, v in results.items() if k != "per_item"}, indent=2))


if __name__ == "__main__":
    main()
