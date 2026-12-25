"""Example verifiers: turn ordinary Python into ground truth for the loop.

The strongest check is one that code can run and repeat (post 11, Section 2). Here a
candidate is a *namespace* (a dict mapping names to objects, e.g. the functions
a model "wrote"), and the verifier runs input/expected cases against it.
"""
from __future__ import annotations

import copy
import traceback
from typing import Callable, Iterable, Tuple

from .loop import VerifyResult


def test_cases(
    fn_name: str,
    cases: Iterable[Tuple[tuple, object]],
) -> Callable[[dict], VerifyResult]:
    """Build a verifier from ``(args, expected)`` cases for one function.

    The returned callable takes a namespace dict, looks up ``fn_name``, runs
    every case, and returns a :class:`VerifyResult`. On failure the report names
    each failing case (a raised exception is reported, not propagated), so the
    model gets something specific to fix.

    Two limits. There is no timeout, so a candidate that never returns blocks the
    loop. And results are compared with ``==``, so 1 passes where True is expected.
    """
    cases = copy.deepcopy(list(cases))  # arguments that cannot be copied fail here, not in the loop
    if not cases:                       # a gate that checks nothing passes everything
        raise ValueError("at least one case is needed")

    def verify(namespace: dict) -> VerifyResult:
        fn = namespace.get(fn_name) if isinstance(namespace, dict) else None
        if not callable(fn):
            return VerifyResult(False, f"no callable named {fn_name!r} was defined")
        failures = []
        for args, expected in cases:
            # The comparison and the repr can run the candidate's code too, so they stand inside the try.
            try:
                # Copies: a candidate that sorts its list must not change the case.
                given, want = copy.deepcopy((args, expected))
                got = fn(*given)
                if got != want:
                    failures.append(f"{fn_name}{args!r} == {got!r}, expected {expected!r}")
            except (Exception, SystemExit) as exc:  # sys.exit() is no Exception, and it would end the loop
                error = "".join(traceback.format_exception_only(exc)).strip()  # works even if str(exc) fails
                failures.append(f"{fn_name}{args!r} raised {error}")
        if failures:
            return VerifyResult(False, "; ".join(failures))
        return VerifyResult(True)

    return verify
