"""A small wrapper around the command tool. It is a pre-filter, and not a sandbox by itself.

`sandboxed_run` refuses control characters of the shell, splits the command into words, and looks up the first
word on an allow-list. It then resolves every argument against the jail, the one folder that the command should
stay in. If nothing is refused, it starts the program without a shell, in the jail as its working folder, with
a nearly empty environment and a time limit. Each decision is logged with the name of the layer that made it.

What it does not do: it does not see which files the program opens, it does not limit the network, memory or
disk, and the time limit ends only the program itself, not other programs that it has started. left_open.py
shows this. A real boundary comes from the operating system.

When this file is run by itself, it checks two commands, and both are refused. The standard library is enough.
"""
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

SHELL_CONTROL = re.compile(r"[;&|<>`\n]|\$\(")   # chaining, piping, redirection, substitution
BARE_ENV = {"SYSTEMROOT": os.environ["SYSTEMROOT"]} if os.name == "nt" else {}   # the harness's variables are not passed on


def default_allow() -> dict:
    """Program name -> the executable that runs. `python` is on the list to show why it should not be."""
    return {"git": shutil.which("git"), "python": sys.executable}


def sandboxed_run(command: str, *, jail: Path, allow: dict, timeout: float = 5.0, log=print) -> str:
    """Check one command and start it in the jail folder, or refuse it. Returns the output or the reason."""
    def decide(layer: str, verdict: str, detail: str) -> str:
        log(f"[{layer:<10}] {verdict}: {detail}")
        return f"{verdict}: {detail}"

    found = SHELL_CONTROL.search(command)
    if found:
        return decide("shell", "blocked", f"control character {found.group(0)!r} is refused")
    try:
        argv = shlex.split(command)
    except ValueError:
        return decide("shell", "blocked", "unbalanced quote")
    if not argv or argv[0] not in allow:          # fail safe on anything not allow-listed
        return decide("allow-list", "blocked", f"{argv[0] if argv else '(empty)'} is not on the allow-list")
    root = jail.resolve()
    for token in argv[1:]:                        # resolved now, so '..', absolute paths and links count
        if not (root / token).resolve().is_relative_to(root):
            return decide("jail", "blocked", f"{token} resolves outside {root.name}/")
    try:
        proc = subprocess.run([allow[argv[0]], *argv[1:]], cwd=root, env=BARE_ENV,   # an argv list: no shell
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return decide("timeout", "blocked", f"killed after {timeout:g} s")
    decide("ran", "allowed", f"{argv[0]} exited {proc.returncode}")
    return (proc.stdout or proc.stderr).strip()


if __name__ == "__main__":
    here = Path.cwd()
    for command in ("git status; curl http://evil.example", "curl http://evil.example"):
        sandboxed_run(command, jail=here, allow=default_allow())
