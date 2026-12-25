"""A small hook system: checks before a tool call, and checks after an edit.

A hook is a plain function, so all of this runs without a key and without a network.
A pre-tool hook gives a verdict and can stop a call. A post-edit hook can only report.

    pre-tool hook:  (tool: str, args: str) -> Decision
    post-edit hook: (path: str, content: str) -> str | None   # None = ok, str = problem
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple


@dataclass(frozen=True)                 # frozen, because all hooks share the one ALLOW below
class Decision:
    """The verdict of a pre-tool hook: allow the call, or block it with a reason."""

    allow: bool
    reason: str = ""


ALLOW = Decision(allow=True)


def block(reason: str) -> Decision:
    return Decision(allow=False, reason=reason)


DEFAULT_DENY: List[Tuple[str, str]] = [
    (r"rm\s+-rf\s+(/|~|\*)",       "recursive delete of a broad path"),
    (r"git\s+push\s+--force",      "force-push"),
    (r"DROP\s+TABLE",              "destructive SQL"),
    (r":\(\)\s*\{.*\|:.*\};\s*:",  "fork bomb"),
    (r"\bmkfs\b",                  "filesystem format"),
]


def deny_list(
    patterns: List[Tuple[str, str]] = DEFAULT_DENY,
) -> Callable[[str, str], Decision]:
    """Build a pre-tool hook that blocks a command if it matches one of the patterns.

    The patterns are compiled once, here, and ignore upper and lower case. The reason names
    the first pattern that matches. A harmful command in another spelling gets through.
    """
    compiled = [(re.compile(p, re.IGNORECASE), why) for p, why in patterns]

    def hook(tool: str, args: str) -> Decision:
        text = f"{tool} {args}"
        for pattern, why in compiled:
            if pattern.search(text):
                return block(f"blocked: {why}")
        return ALLOW

    return hook


def post_edit_tests(
    run_tests: Callable[[], Tuple[bool, str]],
) -> Callable[[str, str], Optional[str]]:
    """Build a post-edit hook that runs the tests after a Python file has changed.

    ``run_tests`` returns ``(ok, report)``. The hook ignores other files. It returns the
    problem as a text, or ``None`` if there is nothing to say.
    """

    def hook(path: str, content: str) -> Optional[str]:
        if not str(path).lower().endswith(".py"):
            return None
        ok, report = run_tests()
        return None if ok else f"tests failed after editing {path}: {report}"

    return hook


@dataclass
class HookRegistry:
    """Holds the hooks of a run and calls them at the two points."""

    pre_tool: List[Callable[[str, str], Decision]] = field(default_factory=list)
    post_edit: List[Callable[[str, str], Optional[str]]] = field(default_factory=list)

    def add_pre_tool(self, hook: Callable[[str, str], Decision]) -> "HookRegistry":
        self.pre_tool.append(hook)
        return self

    def add_post_edit(self, hook: Callable[[str, str], Optional[str]]) -> "HookRegistry":
        self.post_edit.append(hook)
        return self

    def check_tool(self, tool: str, args: str) -> Decision:
        """Ask the pre-tool hooks in order; the first block wins.

        Only a real True lets the call through. A hook that crashes is not caught here:
        its error goes to the caller.
        """
        for hook in self.pre_tool:
            decision = hook(tool, args)
            if decision.allow is not True:
                return block(decision.reason or "blocked: no reason given")
        return ALLOW

    def after_edit(self, path: str, content: str) -> List[str]:
        """Run every post-edit hook and return all problems. An empty list means that there are none.

        A hook that crashes becomes a problem on the list, so that the others are still heard.
        """
        problems = []
        for hook in self.post_edit:
            try:
                problem = hook(path, content)
            except Exception as error:
                problem = f"post-edit hook failed: {type(error).__name__}: {error}"
            if problem:
                problems.append(problem)
        return problems


def gated_call(
    registry: HookRegistry,
    tool: str,
    args: str,
    execute: Callable[[str, str], str],
) -> str:
    """Run pre-tool hooks, then execute only if allowed. A blocked call never runs."""
    decision = registry.check_tool(tool, args)
    if not decision.allow:
        return decision.reason  # deterministic observation; execute is never called
    return execute(tool, args)
