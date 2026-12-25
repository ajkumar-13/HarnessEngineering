"""The verification gate: turn the workspace into pass/fail ground truth.

A harness that exits on the model *saying* it is done is a victory declaration
waiting to happen (Post 05). Here a verifier first checks the work against
something objective (Post 11): test cases for a function that the agent wrote
into the workspace.
"""
from __future__ import annotations

import copy
import traceback
from dataclasses import dataclass
from typing import Callable, Iterable, Tuple

from .tools import Workspace


@dataclass
class Candidate:
    """What the gate judges: the model's final text plus the work it produced."""
    answer: str | None
    workspace: Workspace


@dataclass
class VerifyResult:
    """The verdict. ``report`` is empty on success and specific on failure."""
    ok: bool
    report: str = ""


Verifier = Callable[[Candidate], VerifyResult]


def python_function_tests(path: str, fn_name: str,
                          cases: Iterable[Tuple[tuple, object]]) -> Verifier:
    """Build a verifier that execs a workspace file and runs cases against a
    function it defines. An ordinary exception is reported, never propagated.

    The model's code runs inside the harness: ``sys.exit()`` gets through, and an
    endless loop never returns. Post 14 says what would contain it.
    """
    cases = copy.deepcopy(list(cases))   # arguments that cannot be copied fail here
    if not cases:
        raise ValueError("a gate without cases would pass everything")

    def why(exc: Exception) -> str:   # also works if the exception cannot print itself
        return "".join(traceback.format_exception_only(exc)).strip()

    def verify(candidate: Candidate) -> VerifyResult:
        source = candidate.workspace.files.get(path)
        if source is None:
            return VerifyResult(False, f"no file was written at {path!r}")
        namespace: dict = {}
        try:
            # dont_inherit: the __future__ import of this module must not reach the file
            exec(compile(source, path, "exec", dont_inherit=True), namespace)
        except Exception as exc:
            return VerifyResult(False, f"{path} failed to import: {why(exc)}")
        fn = namespace.get(fn_name)
        if not callable(fn):
            return VerifyResult(False, f"no callable named {fn_name!r} in {path}")
        failures = []
        for args, expected in cases:
            try:
                given, want = copy.deepcopy((args, expected))   # an attempt must not change the cases
                if (got := fn(*given)) != want:
                    failures.append(f"{fn_name}{args!r} == {got!r}, expected {expected!r}")
            except Exception as exc:
                failures.append(f"{fn_name}{args!r} raised {why(exc)}")
        if failures:
            return VerifyResult(False, "; ".join(failures))
        return VerifyResult(True)

    return verify
