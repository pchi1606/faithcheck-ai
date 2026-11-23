"""Command line interface: faithcheck --answer ... --context ..."""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .faithfulness import check_faithfulness


def main(argv=None) -> None:
    p = argparse.ArgumentParser(
        prog="faithcheck",
        description="Check whether an LLM answer is supported by its context.",
    )
    p.add_argument("--answer", required=True, help="The generated text to verify.")
    p.add_argument(
        "--context",
        action="append",
        required=True,
        dest="contexts",
        metavar="CONTEXT",
        help="Source context text (repeatable).",
    )
    p.add_argument("--model", default=None, help="Hugging Face NLI model id.")
    p.add_argument("--json", action="store_true", help="Emit JSON instead of text.")
    p.add_argument("--version", action="version", version=f"faithcheck {__version__}")
    args = p.parse_args(argv)

    scorer = None
    if args.model:
        from .nli import NLIScorer

        scorer = NLIScorer(args.model)

    try:
        report = check_faithfulness(args.answer, args.contexts, scorer=scorer)
    except ImportError as exc:
        print(f"faithcheck: error: {exc}", file=sys.stderr)
        sys.exit(1)

    if args.json:
        print(
            json.dumps(
                {
                    "score": report.score,
                    "mean_entailment": report.mean_entailment,
                    "claims": [
                        {
                            "text": c.text,
                            "verdict": c.verdict,
                            "entailment": c.entailment,
                            "contradiction": c.contradiction,
                            "best_context_index": c.best_context_index,
                        }
                        for c in report.claims
                    ],
                },
                indent=2,
            )
        )
    else:
        print(report.summary())


if __name__ == "__main__":
    main()
