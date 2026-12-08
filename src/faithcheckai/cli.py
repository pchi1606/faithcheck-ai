"""Command line interface: faithcheck-ai --answer ... --context ...

Two modes: the default mode runs the scorer based faithfulness
check; ``--judge`` runs the API backed LLM judge instead. Results
print as plain text, or as JSON with ``--json``.
"""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .faithfulness import check_faithfulness


def main(argv=None) -> None:
    """Run the command line interface.

    Parses ``argv`` (the process arguments when ``argv`` is None),
    runs the selected check, and prints the report. An error in
    judge mode, or a missing ``nli`` extra in the default mode,
    prints the error to stderr and exits with status 1.
    """
    p = argparse.ArgumentParser(
        prog="faithcheck-ai",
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
    p.add_argument(
        "--judge",
        action="store_true",
        help="Use the API backed LLM judge checker (Gemini) instead of the "
        "NLI scorer. With --judge, --model selects the judge model id and "
        "the repeated --context values are joined into one context block.",
    )
    p.add_argument("--query", default="", help="Query text for --judge mode.")
    p.add_argument(
        "--api-key",
        action="append",
        default=None,
        dest="api_keys",
        metavar="KEY",
        help="Gemini API key for --judge mode (repeatable; rotation across "
        "keys on 429/503 is part of the configuration). Defaults to the "
        "FAITHCHECKAI_GEMINI_API_KEYS / GEMINI_API_KEY / GOOGLE_API_KEY "
        "environment variables.",
    )
    p.add_argument("--json", action="store_true", help="Emit JSON instead of text.")
    p.add_argument("--version", action="version", version=f"faithcheck-ai {__version__}")
    args = p.parse_args(argv)

    if args.judge:
        from .judge import JUDGE_MODEL, JudgeClient

        client = JudgeClient(
            api_keys=args.api_keys, model=args.model or JUDGE_MODEL
        )
        report = client.check(
            args.answer, "\n\n".join(args.contexts), query=args.query
        )
        if args.json:
            print(
                json.dumps(
                    {
                        "score": report.score,
                        "hallucinated": report.hallucinated,
                        "error": report.error,
                        "error_kind": report.error_kind,
                        "provenance": report.provenance,
                        "claims": [
                            {
                                "text": c.text,
                                "verdict": c.verdict,
                                "ground": c.ground,
                            }
                            for c in report.claims
                        ],
                    },
                    indent=2,
                )
            )
        elif report.error is not None:
            print(f"faithcheck-ai: error: {report.summary()}", file=sys.stderr)
        else:
            print(report.summary())
        if report.error is not None:
            sys.exit(1)
        return

    scorer = None
    if args.model:
        from .nli import NLIScorer

        scorer = NLIScorer(args.model)

    try:
        report = check_faithfulness(args.answer, args.contexts, scorer=scorer)
    except ImportError as exc:
        print(f"faithcheck-ai: error: {exc}", file=sys.stderr)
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
