"""The verification loop: propose, check, and try again until the check passes (post 11).

``generate`` stands for the model and ``verify`` for the gate. Both are ordinary
functions, so the loop runs here with no key and no network. In a real harness,
``generate`` calls a model and ``verify`` runs the tests.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional


@dataclass
class VerifyResult:
    """The verdict from a check.

    ``report`` is empty on success and verbose on failure: the failing test,
    the assertion, the diff, or whatever else the model needs to correct itself.
    """

    ok: bool
    report: str = ""


@dataclass
class Solution:
    """The outcome of a verification loop."""

    candidate: object
    attempts: int
    verified: bool
    report: str = ""


def solve(
    generate: Callable[[Optional[str]], object],
    verify: Callable[[object], VerifyResult],
    *,
    max_attempts: int = 5,
) -> Solution:
    """Propose a candidate, check it, and try again until it passes or the attempts run out.

    ``generate(feedback)`` receives the previous failure report (or ``None`` on
    the first attempt) and returns a candidate. ``verify(candidate)`` returns a
    :class:`VerifyResult`. Success is silent (the candidate is returned as soon
    as a check passes); failure is verbose (its report is fed back into
    ``generate``). The ``max_attempts`` cap is the iteration cap (post 03,
    exit (2)) applied to corrections. Without a cap, a repair loop
    can repeat the same useless attempt for ever (a doom loop).

    The returned :class:`Solution` carries ``verified``; a caller that must not
    ship unverified work should check it before using ``candidate``.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")

    feedback: Optional[str] = None
    result = VerifyResult(ok=False, report="not attempted")
    candidate: object = None
    for attempt in range(1, max_attempts + 1):
        candidate = generate(feedback)          # the model proposes, given the last report
        result = verify(candidate)              # ground truth: tests, a schema, a judge
        if result.ok:
            return Solution(candidate, attempt, verified=True)
        feedback = result.report                # failure is verbose: feed it back in
    return Solution(candidate, max_attempts, verified=False, report=result.report)
