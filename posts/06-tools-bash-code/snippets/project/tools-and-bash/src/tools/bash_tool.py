"""One general-purpose tool, bash, with a deny-list in front of the runner.

The runner is the function that starts the command. The deny-list is checked before
it, so a command that matches a pattern is refused and never starts. The runner is
passed in from outside, which lets the tests work without a real shell. This is a
first filter and not a boundary: post 14 adds the sandbox. The output is not
shortened either, so a long log goes back to the model as it is.
"""
from __future__ import annotations

import re
from typing import Callable

from .registry import Tool

# Refused outright. The patterns compare spellings, so the list is never complete:
# the same deletion written another way gets through.
DENY = [
    r"\brm\s+-[rf]", r"\brm\s+--no-preserve-root", r"\bmkfs\b", r"\bdd\s+if=",
    r":\(\)\s*\{\s*:\s*\|\s*:", r"\bshutdown\b", r"\breboot\b",
    r"\bgit\s+push\b[^\n]*--force", r"\bsudo\b", r">\s*/dev/sd",
    r"\bDROP\s+TABLE\b", r"\bchmod\s+-R\s+0*777\s+/",
]

Runner = Callable[[str, float], "tuple[str, int]"]

BASH_SCHEMA = {
    "type": "object",
    "properties": {"command": {"type": "string"}},
    "required": ["command"],
    "additionalProperties": False,
}

BASH_DESCRIPTION = (
    "Run a shell command and return its combined stdout/stderr. Use for file "
    "operations, builds, tests, and one-off scripts. Do NOT use for destructive "
    "operations; dangerous commands are refused."
)


def subprocess_runner(command: str, timeout: float) -> "tuple[str, int]":
    import subprocess
    proc = subprocess.run(command, shell=True, capture_output=True,
                          text=True, timeout=timeout)
    output = (proc.stdout or "") + (proc.stderr or "")
    return output.strip(), proc.returncode


def make_bash_tool(runner: Runner = subprocess_runner, *, timeout: float = 10.0,
                   deny: list[str] = DENY) -> Tool:
    patterns = [re.compile(p, re.IGNORECASE) for p in deny]

    def run(args: dict) -> str:
        command = str(args.get("command", ""))
        for pattern in patterns:
            if pattern.search(command):
                return f"blocked: command matches a deny-list rule ({pattern.pattern})"
        try:
            output, code = runner(command, timeout)
        except Exception as e:
            return f"error: {type(e).__name__}: {e}"
        prefix = "" if code == 0 else f"(exit {code}) "
        return prefix + (output if output else "(no output)")

    return Tool("bash", BASH_DESCRIPTION, BASH_SCHEMA, run)
