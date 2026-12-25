"""One general-purpose tool, bash, with a deny-list in front of the runner.

The runner is the function that starts the command. The deny-list is checked before
it, so a command that matches a pattern is refused and never starts. The runner is
passed in from outside, which lets most tests work without a real shell. This is a
first filter and not a boundary: post 14 explains the sandbox. The output is not
shortened either, so a long log goes back to the model as it is.
"""
from __future__ import annotations

import contextlib
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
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


def find_bash() -> str | None:
    """The path of bash, or None. On Windows, it is the bash that comes with Git."""
    if sys.platform != "win32":
        return shutil.which("bash")
    # A plain search could find System32's bash.exe, which starts a separate Linux.
    git = shutil.which("git")
    folders = list(Path(git).parents) if git else []
    folders.append(Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git")
    for folder in folders:
        if (folder / "bin" / "bash.exe").exists():
            return str(folder / "bin" / "bash.exe")
    return None


def kill_tree(proc: subprocess.Popen) -> None:
    """End the shell and the programs it started. Killing only the shell leaves them running.

    On Windows, a program whose own parent has already ended is not found and goes on.
    """
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        os.killpg(proc.pid, signal.SIGKILL)
    proc.wait()


def subprocess_runner(command: str, timeout: float) -> "tuple[str, int]":
    """Run the command in bash and return what it printed, with the exit status.

    A program that the command leaves in the background (`server &`) goes on running
    after the shell has ended.
    """
    bash = find_bash()
    if bash is None:
        raise RuntimeError("bash not found; on Windows, install Git for Windows")
    # Output goes to a file, not a pipe: a pipe stays open as long as any program holds it.
    out, path = tempfile.mkstemp()
    try:
        # The command travels in a variable, because Windows can change quotes, backslashes
        # and line breaks in an argument. No stdin, so a command that asks does not wait.
        proc = subprocess.Popen([bash, "-c", 'eval "$HARNESS_COMMAND"'],
                                env={**os.environ, "HARNESS_COMMAND": command},
                                stdin=subprocess.DEVNULL, stdout=out,
                                stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = proc.wait(timeout)
        except subprocess.TimeoutExpired:
            kill_tree(proc)
            raise TimeoutError(f"stopped after {timeout:g} seconds") from None
        except BaseException:           # Ctrl-C must not leave the command running
            kill_tree(proc)
            raise
        return Path(path).read_text(encoding="utf-8", errors="replace").rstrip(), code
    finally:
        os.close(out)
        with contextlib.suppress(OSError):   # a background program may still hold the file
            os.unlink(path)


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
