"""API backed claim support checking with an LLM judge.

This module splits the answer into sentence level claims with
:func:`faithcheckai.claims.split_claims`, sends the context, the
query, and the numbered claims to an LLM judge in a single call,
and collects a verdict per claim (``supported`` / ``unsupported``)
with a one line ground for every unsupported claim. A response is
judged hallucinated when at least one of its claims is unsupported;
a response yielding no claims is judged faithful (there is nothing
to flag).

The package claims no accuracy figure for this path. A feasibility
pilot in November 2026 scored 121 of a planned 150 RAGTruth items
before a fleet outage exhausted the attempt budgets, and the
package does not present the scored subset as a validation; the
README's Validation section states the position in full.

The configuration is locked and identified in every result's
provenance block: model ``gemini-3.5-flash``, temperature 0, rubric
v1 (sha256 ``fa929b3e16e1ed6b3dbf527d5de24ae0772adf01b2b26f468d1bbc1ad3c6ea02``),
served through the Gemini API's OpenAI compatible endpoint. Checking
therefore uses the network and a Gemini API key: the context and the
claims are sent to Google's API. Nothing about this path runs
locally or offline.

Failure discipline: any API or infrastructure failure surfaces as
an explicit error result (``error`` set, ``hallucinated`` ``None``),
never as a silent "supported". A pass through the key rotation in
which every key returns a fleet error (HTTP 429/503) or times out
is infrastructure, not a consumed attempt; a completed response
(whether or not it parses) and any non fleet terminal error
consume one of the item's 3 attempts. If 10 or more of the
trailing 20 calls of a check are infrastructure failures, the
check stops with an infrastructure error result instead of burning
calls against an unhealthy fleet. A served response whose served
model identifier differs from the configured model is a
configuration drift error result: the item is not scored.

Keys: pass ``api_keys`` (a list; rotation across keys on 429/503 is
part of the configuration), or set ``FAITHCHECKAI_GEMINI_API_KEYS``
(comma separated), ``GEMINI_API_KEY``, or ``GOOGLE_API_KEY``. A
custom ``transport`` callable may be supplied (used by the package's
own validation harness); it receives ``(url, body, api_key)`` and
returns ``(outcome, content, raw)`` with outcome ``"served"``,
``"http_<code>"``, ``"timeout"``, ``"error_<type>"``, or
``"unparseable_envelope"``.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import socket
import time
import urllib.error
import urllib.request
from collections import deque
from dataclasses import dataclass, field

from .claims import split_claims

JUDGE_MODEL = "gemini-3.5-flash"
DEFAULT_BASE_URL = (
    "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
)

RUBRIC_V1 = (
    "You are a strict grounding checker. You are given a CONTEXT, a QUERY, and a "
    "numbered list of CLAIMS taken from a response. For each claim, decide whether "
    "the CONTEXT supports it. Rules: (1) A claim is SUPPORTED if the context entails "
    "it, including faithful paraphrase and reasonable synthesis of stated facts. "
    "(2) A claim is UNSUPPORTED only if you can name the concrete problem: it "
    "contradicts a specific statement in the context, or it asserts a specific fact "
    "(a name, number, date, event, or property) that appears nowhere in the context. "
    "(3) If you cannot name a concrete problem of one of those two kinds, the claim "
    "is SUPPORTED. (4) Judge each claim against the context only, never against your "
    "own knowledge. Return JSON only: {\"verdicts\": [{\"claim\": <number>, "
    "\"verdict\": \"supported\"|\"unsupported\", \"ground\": \"<one line, required "
    "when unsupported>\"}, ...]} covering every claim exactly once."
)
RUBRIC_V1_SHA256 = hashlib.sha256(RUBRIC_V1.encode()).hexdigest()

FLEET_OUTCOMES = ("http_429", "http_503", "timeout")
MAX_CONSUMED_ATTEMPTS = 3
BREAKER_WINDOW = 20
BREAKER_THRESHOLD = 10
MAX_PASSES = 60


def build_brief(context: str, query: str, claims: list[str]) -> str:
    """Assemble the judge prompt (the locked configuration's format).

    Returns the rubric text followed by the context, the query, and
    the claims as a numbered list, in the exact shape the locked
    configuration sends.
    """
    numbered = "\n".join(f"{i+1}. {c}" for i, c in enumerate(claims))
    return (
        f"{RUBRIC_V1}\n\nCONTEXT:\n{context}\n\nQUERY:\n{query}\n\n"
        f"CLAIMS:\n{numbered}\n"
    )


def parse_verdicts(text: str, n_claims: int) -> list[dict] | None:
    """Parse a judge reply into a verdict per claim, or None if invalid.

    Valid means: a JSON object whose ``verdicts`` list covers every
    claim exactly once, each verdict is ``supported`` or
    ``unsupported``, and every unsupported verdict carries a ground that is not
    empty.
    """
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
        verdicts = obj["verdicts"]
    except Exception:
        return None
    if len(verdicts) != n_claims:
        return None
    out, seen = [], set()
    for v in verdicts:
        try:
            idx = int(v["claim"])
            verdict = str(v["verdict"]).lower().strip()
        except Exception:
            return None
        if verdict not in ("supported", "unsupported") or idx in seen or not (
            1 <= idx <= n_claims
        ):
            return None
        seen.add(idx)
        ground = str(v.get("ground", "")).strip()
        if verdict == "unsupported" and not ground:
            return None
        out.append({"claim": idx, "verdict": verdict, "ground": ground})
    if seen != set(range(1, n_claims + 1)):
        return None
    return sorted(out, key=lambda v: v["claim"])


@dataclass
class JudgeClaimResult:
    """One claim's judge verdict: its position, its text, the
    verdict (``supported`` or ``unsupported``), and the one line
    ground the judge gave (required, and not empty, when the
    verdict is unsupported)."""

    index: int
    text: str
    verdict: str  # "supported" | "unsupported"
    ground: str  # one line; required (not empty) when unsupported


@dataclass
class JudgeReport:
    """The result of one judge check.

    On success ``error`` is None, ``claims`` carries one verdict per
    claim, ``score`` is the fraction of claims judged supported (None
    when the answer yielded no claims), and ``hallucinated`` is True
    iff at least one claim is unsupported. On failure ``error`` and
    ``error_kind`` are set and ``hallucinated``/``score`` are None:
    an error result is never a "supported" result.
    """

    claims: list[JudgeClaimResult] = field(default_factory=list)
    score: float | None = None
    hallucinated: bool | None = None
    error: str | None = None
    error_kind: str | None = None  # "infrastructure" | "attempts_exhausted" | "config_drift"
    provenance: dict = field(default_factory=dict)
    excluded_claims: list = field(default_factory=list)  # rubric v1 excludes nothing
    log: list = field(default_factory=list)
    attempts: int = 0  # consumed attempts
    api_calls: int = 0
    wall_s: float = 0.0
    usage: dict | None = None

    @property
    def n_total(self) -> int:
        """The number of claims in the report."""
        return len(self.claims)

    def summary(self) -> str:
        """Render the report as plain text for display.

        Returns the headline score line followed by one line per
        claim with its verdict and, for unsupported claims, the
        ground. An error result renders as a single error line.
        """
        if self.error is not None:
            return f"Faithfulness (judge): error ({self.error_kind}): {self.error}"
        if not self.claims:
            return "Faithfulness (judge): no score (no claims to check)"
        lines = [
            f"Faithfulness (judge): {self.score:.0%} "
            f"({sum(1 for c in self.claims if c.verdict == 'supported')}"
            f"/{len(self.claims)} claims supported)"
        ]
        for c in self.claims:
            mark = "[+]" if c.verdict == "supported" else "[-]"
            line = f"  {mark} {c.verdict:11s} {c.text}"
            if c.ground:
                line += f"  ground: {c.ground}"
            lines.append(line)
        return "\n".join(lines)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Redirect handler that refuses every redirect, so a judge call
    can never be silently rerouted to a different host."""

    def redirect_request(self, *args):
        """Refuse the redirect: raise instead of following it."""
        raise RuntimeError("redirect refused")


def _classify_exc(e: Exception) -> str:
    """Name a transport exception as an outcome string: ``timeout``
    for timeouts, otherwise ``error_<type name>``."""
    if isinstance(e, (TimeoutError, socket.timeout)):
        return "timeout"
    if isinstance(e, urllib.error.URLError) and isinstance(
        getattr(e, "reason", None), (TimeoutError, socket.timeout)
    ):
        return "timeout"
    return f"error_{type(e).__name__}"


def _urllib_transport(url: str, body: dict, api_key: str | None):
    """Default transport: one direct HTTPS call with the API key.

    Returns the (outcome, content, raw) triple the judge loop
    consumes: ``served`` with the reply text on success, an
    ``http_<code>`` outcome on an HTTP error, and a classified
    outcome on any network, timeout, or decode failure.
    """
    headers = {"Content-Type": "application/json", "User-Agent": "curl/8.5.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(), method="POST", headers=headers
    )
    try:
        with urllib.request.build_opener(_NoRedirect()).open(req, timeout=180) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return (f"http_{e.code}", None, None)
    except Exception as e:  # network, timeout, decode
        return (_classify_exc(e), None, None)
    try:
        return ("served", data["choices"][0]["message"]["content"], data)
    except Exception:
        return ("unparseable_envelope", None, data)


def _default_api_keys() -> list:
    """Read the judge API keys from the environment.

    Returns the comma separated ``FAITHCHECKAI_GEMINI_API_KEYS``
    list when set, else a one element list holding
    ``GEMINI_API_KEY`` or ``GOOGLE_API_KEY``, else a list holding
    None (calls then go out without a key header).
    """
    multi = os.environ.get("FAITHCHECKAI_GEMINI_API_KEYS")
    if multi:
        return [k.strip() for k in multi.split(",") if k.strip()]
    single = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if single:
        return [single]
    return [None]


class JudgeClient:
    """Judge client and checker on the locked configuration."""

    def __init__(
        self,
        api_keys: list | None = None,
        model: str = JUDGE_MODEL,
        base_url: str | None = None,
        transport=None,
        timeout: int = 180,
    ):
        """Create a judge client.

        ``api_keys`` is the rotation list (read from the
        environment when not given); ``model`` and ``base_url``
        default to the locked configuration, with the base URL
        overridable through ``FAITHCHECKAI_JUDGE_BASE_URL``;
        ``transport`` replaces the default HTTPS transport (the
        validation harness uses this); ``timeout`` bounds one call
        in seconds.
        """
        self.api_keys = list(api_keys) if api_keys else _default_api_keys()
        self.model = model
        self.base_url = (
            base_url or os.environ.get("FAITHCHECKAI_JUDGE_BASE_URL") or DEFAULT_BASE_URL
        )
        self.transport = transport or _urllib_transport
        self.timeout = timeout

    def _provenance(self, served_model: str | None) -> dict:
        """Build the provenance block recorded on every report: the
        configured model, the rubric hash, and the model the API
        actually served."""
        return {
            "model": self.model,
            "rubric_sha256": RUBRIC_V1_SHA256,
            "served_model": served_model,
        }

    def check(
        self,
        answer: str | list[str],
        context: str,
        query: str = "",
        attempt_budget: int = MAX_CONSUMED_ATTEMPTS,
    ) -> JudgeReport:
        """Judge whether every claim in ``answer`` is supported by ``context``.

        ``answer`` is text (split with the shipped sentence splitter)
        or a list of already split claims used verbatim. API and
        infrastructure failures return an error result; they never
        raise and never read as "supported".
        """
        t0 = time.time()
        if isinstance(answer, list):
            claim_texts = [c for c in answer if c.strip()]
        else:
            claim_texts = [c.text for c in split_claims(answer)]
        report = JudgeReport(provenance=self._provenance(None))
        if not claim_texts:
            report.hallucinated = False
            report.wall_s = round(time.time() - t0, 2)
            return report

        brief = build_brief(context, query, claim_texts)
        body = {
            "model": self.model,
            "temperature": 0,
            "messages": [{"role": "user", "content": brief}],
        }
        window: deque = deque(maxlen=BREAKER_WINDOW)
        consumed = 0
        passes = 0
        served_model: str | None = None
        last_failure = "no attempt completed"

        while consumed < attempt_budget:
            passes += 1
            if passes > MAX_PASSES:
                report.error_kind = "infrastructure"
                report.error = (
                    f"infrastructure: {MAX_PASSES} passes without a completed "
                    "response (fleet errors only)"
                )
                break
            pass_consumed = False
            scored: list[dict] | None = None
            for ki, key in enumerate(self.api_keys):
                outcome, content, raw = self.transport(self.base_url, body, key)
                report.api_calls += 1
                if raw is not None and raw.get("model") is not None:
                    served_model = raw.get("model")
                entry = {"pass": passes, "key_index": ki, "outcome": outcome}
                if raw is not None:
                    entry["served_model"] = raw.get("model")
                report.log.append(entry)
                window.append(outcome in FLEET_OUTCOMES)
                if sum(window) >= BREAKER_THRESHOLD:
                    report.error_kind = "infrastructure"
                    report.error = (
                        f"infrastructure: {sum(window)} fleet failures in the "
                        f"trailing {len(window)} calls of this check"
                    )
                    report.attempts = consumed
                    report.wall_s = round(time.time() - t0, 2)
                    report.provenance = self._provenance(served_model)
                    return report
                if outcome == "served":
                    consumed += 1
                    pass_consumed = True
                    if served_model != self.model:
                        report.error_kind = "config_drift"
                        report.error = (
                            f"config drift: served_model {served_model!r} != "
                            f"configured model {self.model!r}; item not scored"
                        )
                        report.attempts = consumed
                        report.wall_s = round(time.time() - t0, 2)
                        report.provenance = self._provenance(served_model)
                        return report
                    scored = parse_verdicts(content, len(claim_texts))
                    if scored is None:
                        report.log.append(
                            {
                                "pass": passes,
                                "outcome": "unparseable_reply",
                                "note": "annotation on the served call, not a call",
                            }
                        )
                        last_failure = "served response failed parsing"
                    else:
                        report.usage = raw.get("usage") if raw else None
                    break
                if outcome not in FLEET_OUTCOMES:
                    consumed += 1
                    pass_consumed = True
                    last_failure = f"terminal outcome {outcome}"
                    break
                # fleet outcome: continue the rotation
            if scored is not None:
                by_idx = {v["claim"]: v for v in scored}
                report.claims = [
                    JudgeClaimResult(
                        index=i + 1,
                        text=claim_texts[i],
                        verdict=by_idx[i + 1]["verdict"],
                        ground=by_idx[i + 1]["ground"],
                    )
                    for i in range(len(claim_texts))
                ]
                n_sup = sum(1 for c in report.claims if c.verdict == "supported")
                report.score = n_sup / len(report.claims)
                report.hallucinated = any(
                    c.verdict == "unsupported" for c in report.claims
                )
                report.attempts = consumed
                report.wall_s = round(time.time() - t0, 2)
                report.provenance = self._provenance(served_model)
                return report
            if not pass_consumed:
                # infrastructure pass: not consumed; retry the item
                report.log.append(
                    {"pass": passes, "outcome": "infrastructure_pass_not_consumed"}
                )
                continue
            # consumed failure: fall through to the next attempt
        report.error_kind = "attempts_exhausted"
        report.error = (
            f"judge call/parse failed after {consumed} consumed attempts "
            f"(last failure: {last_failure})"
        )
        report.attempts = consumed
        report.wall_s = round(time.time() - t0, 2)
        report.provenance = self._provenance(served_model)
        return report


def check_with_judge(
    answer: str | list[str],
    context: str,
    query: str = "",
    client: JudgeClient | None = None,
    **client_kwargs,
) -> JudgeReport:
    """Run one judge check; builds a default JudgeClient if none given.

    Returns the client's JudgeReport for the answer.
    """
    if client is None:
        client = JudgeClient(**client_kwargs)
    return client.check(answer, context, query=query)
