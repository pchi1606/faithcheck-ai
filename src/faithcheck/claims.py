"""Split text into sentence-level claims for verification.

Uses a regex splitter built only on the standard library. It handles the common cases well;
known limitations: abbreviations like "U.S." or "e.g." may split incorrectly;
a sentence beginning with a lower-case letter is not recognised as a new
sentence; and a sentence whose terminal punctuation is followed by a
closing quote, parenthesis, or bracket is not split from the next sentence.
For critical use, pre-split your claims and pass them to
``check_faithfulness`` as a list of strings (used verbatim).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])")


@dataclass
class Claim:
    text: str
    index: int


def split_claims(text: str) -> list[Claim]:
    """Split text into a list of Claim objects."""
    text = text.strip()
    if not text:
        return []
    parts = _SENTENCE_RE.split(text)
    return [Claim(text=p.strip(), index=i) for i, p in enumerate(parts) if p.strip()]
