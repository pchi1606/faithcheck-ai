"""Split text into sentence level claims for verification.

The splitter is a regular expression built only on the standard
library. It handles the common cases well. Known limitations:
abbreviations like "U.S." or "e.g." may split incorrectly; a
sentence beginning with a lower case letter is not recognised as a
new sentence; and a sentence whose terminal punctuation is followed
by a closing quote, parenthesis, or bracket is not split from the
next sentence. For critical use, split your claims yourself and
pass them to ``check_faithfulness`` as a list of strings, which is
used verbatim.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])")


@dataclass
class Claim:
    """One claim: its text and its position in the source answer.

    ``index`` is the position the claim held in the answer it was
    split from, so a verdict can always be traced back to the
    sentence it came from.
    """

    text: str
    index: int


def split_claims(text: str) -> list[Claim]:
    """Split text into a list of Claim objects.

    Returns one Claim per sentence found, in order, each carrying
    its position in the answer. Empty or blank text returns an
    empty list.
    """
    text = text.strip()
    if not text:
        return []
    parts = _SENTENCE_RE.split(text)
    return [Claim(text=p.strip(), index=i) for i, p in enumerate(parts) if p.strip()]
