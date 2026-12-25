"""Core types: the workspace, a verdict, a task, and a spec.

The spec is the source of truth a long-horizon run converges on (Post 18): an
ordered list of tasks, each with an objective verifier. The workspace is the
code produced so far. Nothing here needs a model or a network.
"""
from __future__ import annotations

import copy
import traceback
from dataclasses import dataclass, field
from typing import Callable, List


@dataclass
class Workspace:
    """The files produced so far: the state that a run commits (Post 08)."""
    files: dict[str, str] = field(default_factory=dict)

    def snapshot(self) -> dict[str, str]:
        return dict(self.files)


@dataclass
class VerifyResult:
    """Objective ground truth for one task. Verbose on failure (Post 11)."""
    ok: bool
    report: str = ""


# A verifier turns a workspace into a verdict: the evaluator's ground truth.
Verifier = Callable[[Workspace], VerifyResult]


@dataclass
class Task:
    """One unit of the build: a name and the check that says it is done."""
    name: str
    verify: Verifier


@dataclass
class Spec:
    """The whole build, as an ordered list of tasks. When every task has passed
    its check once, the run ends."""
    tasks: List[Task] = field(default_factory=list)


def python_function_verifier(path: str, fn_name: str, cases) -> Verifier:
    """Build a verifier that execs one workspace file and runs cases against a
    function it defines. The file cannot import other files of the workspace.
    Ordinary exceptions are reported; SystemExit gets through."""
    cases = copy.deepcopy(list(cases))   # arguments that cannot be copied fail here
    if not cases:
        raise ValueError("a check without cases would pass everything")

    def verify(ws: Workspace) -> VerifyResult:
        source = ws.files.get(path)
        if source is None:
            return VerifyResult(False, f"no file at {path!r}")
        ns: dict = {}
        try:
            # dont_inherit: the __future__ import of this module must not reach the file
            exec(compile(source, path, "exec", dont_inherit=True), ns)
        except Exception as exc:
            error = "".join(traceback.format_exception_only(exc)).strip()
            return VerifyResult(False, f"{path} import error: {error}")
        fn = ns.get(fn_name)
        if not callable(fn):
            return VerifyResult(False, f"no callable {fn_name!r} in {path}")
        for args, expected in cases:
            try:
                given, want = copy.deepcopy((args, expected))   # an attempt must not change the cases
                if (got := fn(*given)) != want:
                    return VerifyResult(False, f"{fn_name}{args!r} == {got!r}, expected {expected!r}")
            except Exception as exc:
                return VerifyResult(False, f"{fn_name}{args!r} raised {type(exc).__name__}")
        return VerifyResult(True)

    return verify
